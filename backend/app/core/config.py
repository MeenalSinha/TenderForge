"""
TenderForge Centralized Configuration Engine.

Adheres strictly to the "Nothing Hardcoded" principle by loading operational
parameters, thresholds, file limits, parser rules, and AI configurations
from environment variables, .env files, and external YAML configurations.
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application settings validated via Pydantic."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Core Application
    ENVIRONMENT: str = "development"
    # Environments permitted to run without operator-supplied secrets.
    _DEV_ENVIRONMENTS: tuple = ("development", "dev", "local", "test", "testing")
    APP_NAME: str = "TenderForge"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: List[str] = [
        "http://localhost:8000",
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:8000",
        "http://127.0.0.1:5173",
    ]

    # Authentication & Security
    # No default is provided here — the application will refuse to start in production
    # without a valid secret supplied through the environment.  Development environments
    # fall back to a clearly-labelled insecure placeholder (see _validate_production_secrets).
    JWT_SECRET_KEY: str = "__TENDERFORGE_JWT_SECRET_NOT_SET__"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours
    # Default is intentionally low for development speed; must be raised in production.
    # Set to 12+ in production via environment: BCRYPT_ROUNDS=12
    BCRYPT_ROUNDS: int = 4
    AUTH_RATE_LIMIT_PER_MINUTE: int = 30
    REDIS_URL: Optional[str] = None

    # Switch Room Integration
    SWITCH_API_URL: Optional[str] = None
    SWITCH_API_KEY: Optional[str] = None
    SWITCH_WEBHOOK_SECRET: Optional[str] = None

    # Database
    DATABASE_URL: str = "sqlite:///./tenderforge.db"
    DB_ECHO: bool = False
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    # Seconds before a pooled connection is recycled (prevents stale
    # PostgreSQL connections behind load balancers). Default 30 minutes.
    DB_POOL_RECYCLE: int = 1800

    # Storage
    STORAGE_PROVIDER: str = "local"
    STORAGE_ROOT: str = "./storage"
    STORAGE_LOCAL_PATH: str = "./storage"
    TEMP_STORAGE_ROOT: str = "./temp_uploads"
    MAX_UPLOAD_SIZE_BYTES: int = 52428800  # 50 MB

    # Config File Paths
    CONFIG_PATH_APP: str = "./config/application.yaml"
    CONFIG_PATH_DOC_PROCESSING: str = "./config/document_processing.yaml"
    CONFIG_PATH_BID_EVAL: str = "./config/bid_evaluation.yaml"
    CONFIG_PATH_FINANCIAL: str = "./config/financial_policies.yaml"
    CONFIG_PATH_RISK_MATRIX: str = "./config/risk_matrix.yaml"
    CONFIG_PATH_PROCUREMENT_SOURCES: str = "./config/procurement_sources.yaml"
    CONFIG_PATH_OPP_MATCHING: str = "./config/opportunity_matching.yaml"
    CONFIG_PATH_MONITORING: str = "./config/monitoring_policies.yaml"
    CONFIG_PATH_MARKET_INTEL: str = "./config/market_intelligence.yaml"
    PROMPTS_DIR: str = "./config/prompts"

    # AI Provider
    AI_PROVIDER: str = "mock"  # mock, openai, gemini, anthropic, ollama, or none/empty
    AI_MODEL_NAME: str = "gpt-4o"
    AI_API_KEY: Optional[str] = None
    AI_API_BASE_URL: Optional[str] = None
    AI_TEMPERATURE: float = 0.1
    AI_MAX_TOKENS: int = 4096
    AI_TIMEOUT_SECONDS: float = 60.0
    AI_MAX_RETRIES: int = 2

    # Cached YAML configurations loaded at runtime
    _app_yaml: Dict[str, Any] = {}
    _doc_yaml: Dict[str, Any] = {}
    _bid_eval_yaml: Dict[str, Any] = {}
    _financial_yaml: Dict[str, Any] = {}
    _risk_matrix_yaml: Dict[str, Any] = {}
    _procurement_sources_yaml: Dict[str, Any] = {}
    _opp_matching_yaml: Dict[str, Any] = {}
    _monitoring_yaml: Dict[str, Any] = {}
    _market_intel_yaml: Dict[str, Any] = {}

    def model_post_init(self, __context: Any) -> None:
        """Load external YAML files and verify critical paths."""
        if self.DATABASE_URL.startswith("postgres://"):
            self.DATABASE_URL = self.DATABASE_URL.replace("postgres://", "postgresql://", 1)
        render_url = os.environ.get("RENDER_EXTERNAL_URL", "").strip().rstrip("/")
        if render_url and render_url not in self.CORS_ORIGINS:
            self.CORS_ORIGINS = [*self.CORS_ORIGINS, render_url]
        self._load_yaml_configs()
        self._ensure_storage_directories()
        self._validate_production_secrets()

    def _validate_production_secrets(self) -> None:
        """Enforce strict production secret policies."""
        is_dev = self.ENVIRONMENT.lower() in ("development", "dev", "local", "test", "testing")

        # Development convenience: derive a unique per-process secret when none is supplied.
        # This keeps local workflows usable while guaranteeing that no real deployment
        # ever shares a known, shipped secret value.
        if is_dev and (not self.JWT_SECRET_KEY or self.JWT_SECRET_KEY == "__TENDERFORGE_JWT_SECRET_NOT_SET__"):
            self.JWT_SECRET_KEY = "dev-only-" + secrets.token_urlsafe(48)

        if self.ENVIRONMENT.lower() == "production":
            insecure_defaults = [
                "__TENDERFORGE_JWT_SECRET_NOT_SET__",
                "tenderforge-enterprise-secret-key-change-in-production-2026",
                "tenderforge-production-master-secret-key-2026",
                "secret",
                "changeme",
                "",
            ]
            if not self.JWT_SECRET_KEY or self.JWT_SECRET_KEY in insecure_defaults or len(self.JWT_SECRET_KEY) < 32:
                raise ValueError(
                    "CRITICAL PRODUCTION SECURITY ERROR: Insecure or default JWT_SECRET_KEY detected in production environment. "
                    "You must provide a cryptographically strong JWT_SECRET_KEY (at least 32 characters) via environment variable."
                )
            if "tenderforge_secure_password_2026" in self.DATABASE_URL:
                raise ValueError(
                    "CRITICAL PRODUCTION SECURITY ERROR: Default database credentials detected in DATABASE_URL in production environment. "
                    "You must set a secure production database password via POSTGRES_PASSWORD and DATABASE_URL."
                )
            if "*" in self.CORS_ORIGINS:
                raise ValueError(
                    "CRITICAL PRODUCTION SECURITY ERROR: Wildcard CORS origin ('*') is not permitted in production with credentials enabled. "
                    "Configure specific trusted origins via CORS_ORIGINS or application configuration."
                )
            if self.BCRYPT_ROUNDS < 12:
                raise ValueError(
                    "CRITICAL PRODUCTION SECURITY ERROR: BCRYPT_ROUNDS must be 12 or greater in production "
                    f"(currently {self.BCRYPT_ROUNDS})."
                )
            ai_provider = (self.AI_PROVIDER or "").strip().lower()
            if ai_provider in ("mock",):
                raise ValueError(
                    "CRITICAL PRODUCTION SECURITY ERROR: AI_PROVIDER=mock is not permitted in production. "
                    "Configure a real provider (openai, gemini, anthropic, ollama) with valid credentials, "
                    "or disable AI explicitly (AI_PROVIDER=none)."
                )

    def _load_yaml_configs(self) -> None:
        app_path = Path(self.CONFIG_PATH_APP)
        if app_path.exists():
            with open(app_path, "r", encoding="utf-8") as f:
                self._app_yaml = yaml.safe_load(f) or {}
                sec_origins = self._app_yaml.get("security", {}).get("allowed_origins")
                if sec_origins and isinstance(sec_origins, list) and not os.environ.get("CORS_ORIGINS"):
                    self.CORS_ORIGINS = sec_origins

        doc_path = Path(self.CONFIG_PATH_DOC_PROCESSING)
        if doc_path.exists():
            with open(doc_path, "r", encoding="utf-8") as f:
                self._doc_yaml = yaml.safe_load(f) or {}

        bid_path = Path(self.CONFIG_PATH_BID_EVAL)
        if bid_path.exists():
            with open(bid_path, "r", encoding="utf-8") as f:
                self._bid_eval_yaml = yaml.safe_load(f) or {}

        fin_path = Path(self.CONFIG_PATH_FINANCIAL)
        if fin_path.exists():
            with open(fin_path, "r", encoding="utf-8") as f:
                self._financial_yaml = yaml.safe_load(f) or {}

        risk_path = Path(self.CONFIG_PATH_RISK_MATRIX)
        if risk_path.exists():
            with open(risk_path, "r", encoding="utf-8") as f:
                self._risk_matrix_yaml = yaml.safe_load(f) or {}

        src_path = Path(self.CONFIG_PATH_PROCUREMENT_SOURCES)
        if src_path.exists():
            with open(src_path, "r", encoding="utf-8") as f:
                self._procurement_sources_yaml = yaml.safe_load(f) or {}

        match_path = Path(self.CONFIG_PATH_OPP_MATCHING)
        if match_path.exists():
            with open(match_path, "r", encoding="utf-8") as f:
                self._opp_matching_yaml = yaml.safe_load(f) or {}

        mon_path = Path(self.CONFIG_PATH_MONITORING)
        if mon_path.exists():
            with open(mon_path, "r", encoding="utf-8") as f:
                self._monitoring_yaml = yaml.safe_load(f) or {}

        market_path = Path(self.CONFIG_PATH_MARKET_INTEL)
        if market_path.exists():
            with open(market_path, "r", encoding="utf-8") as f:
                self._market_intel_yaml = yaml.safe_load(f) or {}

    def _ensure_storage_directories(self) -> None:
        Path(self.STORAGE_ROOT).mkdir(parents=True, exist_ok=True)
        Path(self.TEMP_STORAGE_ROOT).mkdir(parents=True, exist_ok=True)

    # Dynamic Accessors for YAML-governed properties
    @property
    def allowed_extensions(self) -> List[str]:
        return self._doc_yaml.get("formats", {}).get(
            "allowed_extensions", [".pdf", ".docx", ".txt", ".csv", ".xlsx"]
        )

    @property
    def mime_mappings(self) -> Dict[str, str]:
        return self._doc_yaml.get("formats", {}).get("mime_mappings", {})

    @property
    def chunk_size_chars(self) -> int:
        return self._doc_yaml.get("segmentation", {}).get("chunk_size_chars", 1200)

    @property
    def chunk_overlap_chars(self) -> int:
        return self._doc_yaml.get("segmentation", {}).get("chunk_overlap_chars", 200)

    @property
    def min_chunk_size_chars(self) -> int:
        return self._doc_yaml.get("segmentation", {}).get("min_chunk_size_chars", 100)

    @property
    def min_page_char_threshold(self) -> int:
        return (
            self._doc_yaml.get("parsers", {})
            .get("pdf", {})
            .get("min_page_char_threshold", 40)
        )

    @property
    def requirement_categories(self) -> List[str]:
        return self._doc_yaml.get("intelligence", {}).get(
            "categories", ["eligibility", "technical", "financial", "submission", "general"]
        )

    @property
    def requirement_classifications(self) -> List[str]:
        return self._doc_yaml.get("intelligence", {}).get(
            "classifications", ["mandatory", "optional", "desirable"]
        )

    @property
    def default_workspace_id(self) -> str:
        return self._app_yaml.get("workspaces", {}).get(
            "default_id", "ws-default-0000-0000-000000000000"
        )

    @property
    def default_organization_id(self) -> str:
        return self._app_yaml.get("workspaces", {}).get(
            "default_organization_id", "org-default-0000-0000-000000000000"
        )

    @property
    def bid_evaluation_config(self) -> Dict[str, Any]:
        return self._bid_eval_yaml.get("bid_evaluation", {})

    @property
    def financial_policies_config(self) -> Dict[str, Any]:
        return self._financial_yaml.get("financial_policies", {})

    @property
    def risk_matrix_config(self) -> Dict[str, Any]:
        return self._risk_matrix_yaml.get("risk_matrix", {})

    @property
    def rbac_config(self) -> Dict[str, Any]:
        return self._app_yaml.get("rbac", {})

    @property
    def deadlines_config(self) -> Dict[str, Any]:
        return self._app_yaml.get("deadlines", {})

    @property
    def procurement_sources_config(self) -> Dict[str, Any]:
        return self._procurement_sources_yaml.get("procurement_sources", {})

    @property
    def opportunity_matching_config(self) -> Dict[str, Any]:
        return self._opp_matching_yaml.get("opportunity_matching", {})

    @property
    def monitoring_policies_config(self) -> Dict[str, Any]:
        return self._monitoring_yaml.get("monitoring_policies", {})

    @property
    def market_intelligence_config(self) -> Dict[str, Any]:
        return self._market_intel_yaml.get("market_intelligence", {})

    @property
    def is_ai_configured(self) -> bool:
        provider = (self.AI_PROVIDER or "").strip().lower()
        if not provider or provider in ("none", "disabled", "null"):
            return False
        if provider == "mock":
            return True
        # For remote providers, require an API key or base URL
        if provider in ("openai", "gemini", "anthropic"):
            return bool(self.AI_API_KEY and self.AI_API_KEY.strip())
        if provider == "ollama":
            return bool(self.AI_API_BASE_URL and self.AI_API_BASE_URL.strip())
        return False

    def masked_dict(self) -> Dict[str, Any]:
        """Return safe settings dictionary with sensitive fields redacted."""
        data = self.model_dump()
        if data.get("AI_API_KEY"):
            data["AI_API_KEY"] = "***REDACTED***"
        if "password" in data.get("DATABASE_URL", "").lower():
            data["DATABASE_URL"] = "***REDACTED_DB_URL***"
        if data.get("REDIS_URL") and "@" in data["REDIS_URL"]:
            data["REDIS_URL"] = "***REDACTED_REDIS_URL***"
        return data


# Singleton instance
settings = Settings()

