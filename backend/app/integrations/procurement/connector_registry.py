"""
Procurement Connector Registry and Factory.

Design note — no silent fallback:
  An unrecognised connector_type raises ValueError immediately.
  Callers must specify an explicit type or use 'mock_sandbox' in test/demo environments.
  Silently substituting a mock connector for an unknown production type would mask
  configuration errors and produce misleading sync results.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Type

from backend.app.core.config import settings
from backend.app.integrations.procurement.base_connector import BaseProcurementConnector
from backend.app.integrations.procurement.manual_connector import ManualImportConnector
from backend.app.integrations.procurement.mock_sandbox_connector import MockSandboxConnector
from backend.app.integrations.procurement.open_tender_connector import OpenTenderApiConnector


class ConnectorRegistry:
    """Registry maintaining available connector classes and constructing instances."""

    _connectors: Dict[str, Type[BaseProcurementConnector]] = {
        "manual_import": ManualImportConnector,
        "open_contracting": OpenTenderApiConnector,
        "government_portal": OpenTenderApiConnector,
        "mock_sandbox": MockSandboxConnector,
    }

    @classmethod
    def register(cls, connector_type: str, connector_cls: Type[BaseProcurementConnector]) -> None:
        cls._connectors[connector_type] = connector_cls

    @classmethod
    def get_connector(
        cls,
        source_id: str,
        connector_type: str,
        config: Dict[str, Any],
        security_config: Optional[Dict[str, Any]] = None,
    ) -> BaseProcurementConnector:
        connector_cls = cls._connectors.get(connector_type)
        if not connector_cls:
            # Fail explicitly rather than silently degrading to a mock connector.
            # This surfaces misconfigured procurement sources immediately instead of
            # running a sync that produces synthetic data the operator cannot distinguish
            # from real procurement data.
            available = ", ".join(cls._connectors.keys())
            raise ValueError(
                f"Unknown procurement connector type '{connector_type}' for source '{source_id}'. "
                f"Available types: {available}. "
                "Register a custom connector with ConnectorRegistry.register() or use one of the built-in types."
            )
        if connector_type == "mock_sandbox" and settings.ENVIRONMENT.lower() == "production":
            raise ValueError(
                "MockSandboxConnector is prohibited in production environments."
            )
        return connector_cls(source_id=source_id, config=config, security_config=security_config)

    @classmethod
    def list_available_types(cls) -> list[str]:
        return list(cls._connectors.keys())

