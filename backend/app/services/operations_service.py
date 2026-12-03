"""Phase 18 & 19: Platform Reliability, Tenant-Scoped Cache, Backup/Restore Verification & Release Preflight."""

from __future__ import annotations

import hashlib
import json
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.infrastructure.database.models import (
    BackupVerificationRecord,
    ConnectorRun,
    ProcessingJob,
    WebhookDelivery,
)


class TenantTTLCache:
    """Tenant-isolated in-memory TTL cache with explicit invalidation."""

    def __init__(self, ttl_seconds: float = 60.0) -> None:
        self.ttl_seconds = ttl_seconds
        self._store: Dict[Tuple[str, str, str], Tuple[float, Any]] = {}

    def get(self, organization_id: str, namespace: str, key: str) -> Optional[Any]:
        entry = self._store.get((organization_id, namespace, key))
        if not entry:
            return None
        expires_at, value = entry
        if time.monotonic() > expires_at:
            self._store.pop((organization_id, namespace, key), None)
            return None
        return value

    def set(self, organization_id: str, namespace: str, key: str, value: Any) -> None:
        self._store[(organization_id, namespace, key)] = (time.monotonic() + self.ttl_seconds, value)

    def invalidate_org(self, organization_id: str) -> int:
        keys = [k for k in self._store if k[0] == organization_id]
        for k in keys:
            self._store.pop(k, None)
        return len(keys)


class OperationsService:
    """Operational observability, checksummed backup/restore verification, and release preflight."""

    def get_operational_summary(self, db: Session, organization_id: str) -> Dict[str, Any]:
        failed_jobs = db.query(ProcessingJob).filter(ProcessingJob.status == "failed").count()
        queued_jobs = db.query(ProcessingJob).filter(ProcessingJob.status.in_(["queued", "in_progress"])).count()
        failed_connectors = db.query(ConnectorRun).filter(ConnectorRun.status == "failed").count()
        dead_letter_webhooks = (
            db.query(WebhookDelivery)
            .filter(
                WebhookDelivery.organization_id == organization_id,
                WebhookDelivery.delivery_status == "dead_letter",
            )
            .count()
        )
        latest_backup = (
            db.query(BackupVerificationRecord)
            .filter(BackupVerificationRecord.organization_id == organization_id)
            .order_by(BackupVerificationRecord.created_at.desc())
            .first()
        )
        return {
            "organization_id": organization_id,
            "app_version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
            "jobs": {"queued_or_running": queued_jobs, "failed": failed_jobs},
            "connectors": {"failed_runs": failed_connectors},
            "webhooks": {"dead_letter": dead_letter_webhooks},
            "latest_backup": {
                "id": latest_backup.id,
                "checksum_sha256": latest_backup.checksum_sha256,
                "restore_verified": latest_backup.restore_verified,
                "created_at": latest_backup.created_at.isoformat(),
            }
            if latest_backup
            else None,
        }

    def create_and_verify_backup(
        self,
        db: Session,
        organization_id: str,
        user_id: Optional[str] = None,
        payload_data: Optional[Dict[str, Any]] = None,
    ) -> BackupVerificationRecord:
        backup_dir = Path(settings.STORAGE_LOCAL_PATH) / "backups" / organization_id
        backup_dir.mkdir(parents=True, exist_ok=True)
        archive_path = backup_dir / f"backup_{int(time.time())}.zip"

        snapshot = payload_data or {
            "organization_id": organization_id,
            "app_version": settings.APP_VERSION,
            "exported_at": time.time(),
        }
        snapshot_bytes = json.dumps(snapshot, sort_keys=True, indent=2).encode("utf-8")
        snapshot_sha = hashlib.sha256(snapshot_bytes).hexdigest()

        with zipfile.ZipFile(str(archive_path), "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("snapshot.json", snapshot_bytes)
            zf.writestr("checksums.json", json.dumps({"snapshot.json": snapshot_sha}, sort_keys=True).encode("utf-8"))

        archive_bytes = archive_path.read_bytes()
        archive_sha = hashlib.sha256(archive_bytes).hexdigest()

        # Isolated restore verification into TemporaryDirectory
        restore_ok = False
        restore_notes = "Restore verification did not complete."
        with tempfile.TemporaryDirectory() as tmpdir:
            with zipfile.ZipFile(str(archive_path), "r") as zf:
                zf.extractall(tmpdir)
            restored_snap = Path(tmpdir) / "snapshot.json"
            restored_chk = Path(tmpdir) / "checksums.json"
            if restored_snap.exists() and restored_chk.exists():
                chk_map = json.loads(restored_chk.read_text(encoding="utf-8"))
                actual_sha = hashlib.sha256(restored_snap.read_bytes()).hexdigest()
                if actual_sha == chk_map.get("snapshot.json"):
                    restore_ok = True
                    restore_notes = "Extracted to isolated temp dir and verified snapshot.json SHA-256."
                else:
                    restore_notes = "Checksum mismatch during isolated restore verification."

        rec = BackupVerificationRecord(
            organization_id=organization_id,
            backup_type="tenant_snapshot_zip",
            archive_path=archive_path.name,
            checksum_sha256=archive_sha,
            restore_verified=restore_ok,
            restore_notes=restore_notes,
            created_by_user_id=user_id,
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        return rec

    @staticmethod
    def get_release_preflight() -> Dict[str, Any]:
        env = settings.ENVIRONMENT.lower()
        secret_ok = bool(settings.JWT_SECRET_KEY) and len(settings.JWT_SECRET_KEY) >= 16
        prod_secret_safe = not (env == "production" and "dev" in settings.JWT_SECRET_KEY.lower())
        checks = [
            {"check": "jwt_secret_configured", "passed": secret_ok},
            {"check": "production_secret_not_default", "passed": prod_secret_safe},
            {"check": "storage_path_configured", "passed": bool(settings.STORAGE_LOCAL_PATH)},
            {"check": "cors_origins_configured", "passed": bool(settings.CORS_ORIGINS)},
        ]
        all_passed = all(c["passed"] for c in checks)
        return {
            "environment": settings.ENVIRONMENT,
            "app_version": settings.APP_VERSION,
            "ready_for_release": all_passed,
            "checks": checks,
        }
