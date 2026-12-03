"""Phase 18 & 19: Platform Reliability, Tenant-Scoped Cache, Backup/Restore Verification & Release Preflight."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import time
import uuid
import zipfile
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.config import settings
from backend.app.infrastructure.database.models import (
    BackupVerificationRecord,
    Base,
    BidOutcomeRecord,
    BidPackage,
    BidReadinessAssessment,
    BidSubmissionRecord,
    CompanyEvidence,
    ConnectorRun,
    Document,
    GovernanceAuditEvent,
    GovernancePolicy,
    Organization,
    ProcessingJob,
    ProcurementSource,
    Proposal,
    Tender,
    WebhookDelivery,
    Workspace,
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
        failed_jobs = (
            db.query(ProcessingJob)
            .join(Document, ProcessingJob.document_id == Document.id)
            .join(Workspace, Document.workspace_id == Workspace.id)
            .filter(Workspace.organization_id == organization_id, ProcessingJob.status == "failed")
            .count()
        )
        queued_jobs = (
            db.query(ProcessingJob)
            .join(Document, ProcessingJob.document_id == Document.id)
            .join(Workspace, Document.workspace_id == Workspace.id)
            .filter(
                Workspace.organization_id == organization_id,
                ProcessingJob.status.in_(["queued", "in_progress"]),
            )
            .count()
        )
        failed_connectors = (
            db.query(ConnectorRun)
            .join(ProcurementSource, ConnectorRun.source_id == ProcurementSource.id)
            .filter(ProcurementSource.organization_id == organization_id, ConnectorRun.status == "failed")
            .count()
        )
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
        unique_suffix = uuid.uuid4().hex[:8]
        archive_path = backup_dir / f"backup_{int(time.time())}_{unique_suffix}.zip"
        tmp_archive_path = backup_dir / f".backup_{int(time.time())}_{unique_suffix}.zip.tmp"

        org = db.query(Organization).filter(Organization.id == organization_id).first()
        workspaces = db.query(Workspace).filter(Workspace.organization_id == organization_id).all()
        ws_ids = [w.id for w in workspaces]
        documents = db.query(Document).filter(Document.workspace_id.in_(ws_ids)).all() if ws_ids else []
        tenders = db.query(Tender).filter(Tender.workspace_id.in_(ws_ids)).all() if ws_ids else []
        t_ids = [t.id for t in tenders]
        proposals = db.query(Proposal).filter(Proposal.tender_id.in_(t_ids)).all() if t_ids else []
        evidences = db.query(CompanyEvidence).filter(CompanyEvidence.organization_id == organization_id).all()
        readiness = db.query(BidReadinessAssessment).filter(BidReadinessAssessment.organization_id == organization_id).all()
        packages = db.query(BidPackage).filter(BidPackage.organization_id == organization_id).all()
        submissions = db.query(BidSubmissionRecord).filter(BidSubmissionRecord.organization_id == organization_id).all()
        outcomes = db.query(BidOutcomeRecord).filter(BidOutcomeRecord.organization_id == organization_id).all()
        policies = db.query(GovernancePolicy).filter(GovernancePolicy.organization_id == organization_id).all()
        audit_events = db.query(GovernanceAuditEvent).filter(GovernanceAuditEvent.organization_id == organization_id).all()

        business_records = {
            "organizations": [{"id": org.id, "name": org.name, "slug": org.slug}] if org else [],
            "workspaces": [
                {"id": w.id, "organization_id": w.organization_id, "name": w.name, "description": w.description}
                for w in workspaces
            ],
            "documents": [
                {
                    "id": d.id,
                    "workspace_id": d.workspace_id,
                    "original_filename": d.original_filename,
                    "storage_path": d.storage_path,
                    "mime_type": d.mime_type,
                    "file_extension": d.file_extension,
                    "file_size_bytes": d.file_size_bytes,
                    "checksum_sha256": d.checksum_sha256,
                    "document_category": d.document_category,
                    "processing_status": d.processing_status,
                    "current_version": d.current_version,
                    "ocr_required": bool(d.ocr_required),
                }
                for d in documents
            ],
            "tenders": [
                {
                    "id": t.id,
                    "workspace_id": t.workspace_id,
                    "title": t.title,
                    "reference_number": t.reference_number,
                    "issuing_authority": t.issuing_authority,
                    "procurement_category": t.procurement_category,
                    "estimated_value": t.estimated_value,
                    "currency": t.currency,
                    "status": t.status,
                }
                for t in tenders
            ],
            "proposals": [
                {
                    "id": p.id,
                    "tender_id": p.tender_id,
                    "title": p.title,
                    "current_version": p.current_version,
                    "status": p.status,
                }
                for p in proposals
            ],
            "evidence": [
                {
                    "id": e.id,
                    "organization_id": e.organization_id,
                    "title": e.title,
                    "evidence_type": e.evidence_type,
                    "status": e.status,
                }
                for e in evidences
            ],
            "readiness_assessments": [
                {
                    "id": r.id,
                    "tender_id": r.tender_id,
                    "organization_id": r.organization_id,
                    "proposal_id": r.proposal_id,
                    "proposal_version": r.proposal_version,
                    "policy_version": r.policy_version,
                    "overall_status": r.overall_status,
                    "is_superseded": bool(r.is_superseded),
                }
                for r in readiness
            ],
            "bid_packages": [
                {
                    "id": p.id,
                    "tender_id": p.tender_id,
                    "organization_id": p.organization_id,
                    "proposal_id": p.proposal_id,
                    "proposal_version": p.proposal_version,
                    "package_version": p.package_version,
                    "archive_path": p.archive_path,
                    "archive_sha256": p.archive_sha256,
                    "status": p.status,
                }
                for p in packages
            ],
            "bid_submissions": [
                {
                    "id": s.id,
                    "tender_id": s.tender_id,
                    "organization_id": s.organization_id,
                    "package_id": s.package_id,
                    "final_bid_amount": s.final_bid_amount,
                    "currency": s.currency,
                    "submitted_by_user_id": s.submitted_by_user_id,
                    "submission_channel": s.submission_channel,
                    "attested_by_user_id": s.attested_by_user_id,
                }
                for s in submissions
            ],
            "bid_outcomes": [
                {
                    "id": o.id,
                    "submission_id": o.submission_id,
                    "tender_id": o.tender_id,
                    "organization_id": o.organization_id,
                    "outcome": o.outcome,
                    "currency": o.currency,
                    "verification_status": o.verification_status,
                    "recorded_by_user_id": o.recorded_by_user_id,
                }
                for o in outcomes
            ],
            "governance_policies": [
                {
                    "id": p.id,
                    "organization_id": p.organization_id,
                    "policy_name": p.policy_name,
                    "version_number": p.version_number,
                    "rules_json": p.rules_json,
                    "is_active": bool(p.is_active),
                    "changed_by_user_id": p.changed_by_user_id,
                    "change_reason": p.change_reason,
                }
                for p in policies
            ],
            "governance_audit_events": [
                {
                    "id": a.id,
                    "organization_id": a.organization_id,
                    "actor_user_id": a.actor_user_id,
                    "action": a.action,
                    "resource_type": a.resource_type,
                    "resource_id": a.resource_id,
                    "before_values": a.before_values,
                    "after_values": a.after_values,
                    "correlation_id": a.correlation_id,
                    "reason": a.reason,
                    "prev_event_hash": a.prev_event_hash,
                    "event_hash": a.event_hash,
                }
                for a in audit_events
            ],
        }
        snapshot = payload_data or {
            "organization_id": organization_id,
            "app_version": settings.APP_VERSION,
            "exported_at": time.time(),
            "record_counts": {k: len(v) for k, v in business_records.items()},
            "records": business_records,
        }
        snapshot_bytes = json.dumps(snapshot, sort_keys=True, indent=2).encode("utf-8")
        checksums: Dict[str, str] = {"snapshot.json": hashlib.sha256(snapshot_bytes).hexdigest()}

        with zipfile.ZipFile(str(tmp_archive_path), "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("snapshot.json", snapshot_bytes)
            for doc in documents:
                src_path = Path(doc.storage_path)
                if src_path.is_file():
                    safe_name = Path(doc.original_filename).name
                    arc_name = f"documents/{doc.id}/{safe_name}"
                    file_bytes = src_path.read_bytes()
                    checksums[arc_name] = hashlib.sha256(file_bytes).hexdigest()
                    zf.writestr(arc_name, file_bytes)
            zf.writestr("checksums.json", json.dumps(checksums, sort_keys=True, indent=2).encode("utf-8"))

        os.replace(str(tmp_archive_path), str(archive_path))
        archive_bytes = archive_path.read_bytes()
        archive_sha = hashlib.sha256(archive_bytes).hexdigest()

        # Isolated relational database + document-storage restoration verification
        restore_ok = False
        restore_notes = "Restore verification did not complete."
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            with zipfile.ZipFile(str(archive_path), "r") as zf:
                for member in zf.infolist():
                    target = (tmp_root / member.filename).resolve()
                    if not str(target).startswith(str(tmp_root.resolve())):
                        raise ValueError(f"Unsafe ZIP member path '{member.filename}'.")
                zf.extractall(tmpdir)

            restored_snap = tmp_root / "snapshot.json"
            restored_chk = tmp_root / "checksums.json"
            if restored_snap.exists() and restored_chk.exists():
                chk_map: Dict[str, str] = json.loads(restored_chk.read_text(encoding="utf-8"))
                checksum_ok = True
                restored_files = 0
                for rel_path, expected_sha in chk_map.items():
                    candidate = (tmp_root / rel_path).resolve()
                    if not candidate.exists() or hashlib.sha256(candidate.read_bytes()).hexdigest() != expected_sha:
                        checksum_ok = False
                        break
                    if rel_path.startswith("documents/"):
                        restored_files += 1

                if checksum_ok:
                    parsed = json.loads(restored_snap.read_text(encoding="utf-8"))
                    records = parsed.get("records") or {}
                    restore_db_path = tmp_root / "restore_verify.db"
                    restore_engine = create_engine(
                        f"sqlite:///{restore_db_path}",
                        connect_args={"check_same_thread": False},
                    )

                    @event.listens_for(restore_engine, "connect")
                    def _fk_on(dbapi_conn, _conn_rec):
                        cur = dbapi_conn.cursor()
                        cur.execute("PRAGMA foreign_keys=ON")
                        cur.close()

                    Base.metadata.create_all(bind=restore_engine)
                    RestoreSession = sessionmaker(bind=restore_engine)
                    rs = RestoreSession()
                    try:
                        for row in records.get("organizations", []):
                            rs.add(Organization(**row))
                        rs.flush()
                        for row in records.get("workspaces", []):
                            rs.add(Workspace(**row))
                        rs.flush()
                        for row in records.get("documents", []):
                            doc_row = dict(row)
                            safe_name = Path(doc_row["original_filename"]).name
                            restored_doc_file = tmp_root / "documents" / doc_row["id"] / safe_name
                            if restored_doc_file.exists():
                                doc_row["storage_path"] = str(restored_doc_file)
                            rs.add(Document(**doc_row))
                        for row in records.get("tenders", []):
                            rs.add(Tender(**row))
                        rs.flush()
                        for row in records.get("proposals", []):
                            rs.add(Proposal(**row))
                        for row in records.get("evidence", []):
                            rs.add(CompanyEvidence(**row))
                        for row in records.get("readiness_assessments", []):
                            rs.add(BidReadinessAssessment(**row))
                        rs.flush()
                        for row in records.get("bid_packages", []):
                            rs.add(BidPackage(**row))
                        rs.flush()
                        for row in records.get("bid_submissions", []):
                            rs.add(BidSubmissionRecord(**row))
                        rs.flush()
                        for row in records.get("bid_outcomes", []):
                            rs.add(BidOutcomeRecord(**row))
                        for row in records.get("governance_policies", []):
                            rs.add(GovernancePolicy(**row))
                        for row in records.get("governance_audit_events", []):
                            rs.add(GovernanceAuditEvent(**row))
                        rs.commit()

                        restored_counts = {
                            "organizations": rs.query(Organization).count(),
                            "workspaces": rs.query(Workspace).count(),
                            "documents": rs.query(Document).count(),
                            "tenders": rs.query(Tender).count(),
                            "proposals": rs.query(Proposal).count(),
                            "evidence": rs.query(CompanyEvidence).count(),
                            "readiness_assessments": rs.query(BidReadinessAssessment).count(),
                            "bid_packages": rs.query(BidPackage).count(),
                            "bid_submissions": rs.query(BidSubmissionRecord).count(),
                            "bid_outcomes": rs.query(BidOutcomeRecord).count(),
                            "governance_policies": rs.query(GovernancePolicy).count(),
                            "governance_audit_events": rs.query(GovernanceAuditEvent).count(),
                        }
                        # Verify relational join integrity in restored DB
                        joined_tenders = (
                            rs.query(Tender)
                            .join(Workspace, Tender.workspace_id == Workspace.id)
                            .join(Organization, Workspace.organization_id == Organization.id)
                            .count()
                        )
                    finally:
                        rs.close()
                        restore_engine.dispose()

                    total_restored = sum(restored_counts.values())
                    expected_total = sum(parsed.get("record_counts", {}).values())
                    if total_restored == expected_total and joined_tenders == restored_counts["tenders"]:
                        restore_ok = True
                        restore_notes = (
                            f"Restored {total_restored} relational business record(s) across 12 tables (FK joins verified) "
                            f"and {restored_files} document file(s) with SHA-256 verification into isolated SQLite DB."
                        )
                    else:
                        restore_notes = "Restored relational record count or FK join mismatch."
                else:
                    restore_notes = "Checksum mismatch during isolated restore verification."

        rec = BackupVerificationRecord(
            organization_id=organization_id,
            backup_type="tenant_relational_and_storage_zip",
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
    def get_release_preflight(db: Optional[Session] = None) -> Dict[str, Any]:
        env = settings.ENVIRONMENT.lower()
        secret_ok = bool(settings.JWT_SECRET_KEY) and len(settings.JWT_SECRET_KEY) >= 16
        prod_secret_safe = not (env == "production" and "dev" in settings.JWT_SECRET_KEY.lower())
        debug_safe = not (env == "production" and getattr(settings, "DEBUG", False))

        db_ok = True
        if db is not None:
            try:
                db.execute(text("SELECT 1"))
            except Exception:
                db_ok = False

        storage_writable = False
        try:
            st_dir = Path(settings.STORAGE_LOCAL_PATH)
            st_dir.mkdir(parents=True, exist_ok=True)
            probe = st_dir / ".preflight_probe"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
            storage_writable = True
        except Exception:
            storage_writable = False

        checks = [
            {"check": "database_connectivity", "severity": "blocker", "passed": db_ok},
            {"check": "jwt_secret_configured", "severity": "blocker", "passed": secret_ok},
            {"check": "production_secret_not_default", "severity": "blocker", "passed": prod_secret_safe},
            {"check": "debug_disabled_in_production", "severity": "blocker", "passed": debug_safe},
            {"check": "storage_path_writable", "severity": "blocker", "passed": storage_writable},
            {"check": "cors_origins_configured", "severity": "blocker", "passed": bool(settings.CORS_ORIGINS)},
        ]
        all_passed = all(c["passed"] for c in checks if c["severity"] == "blocker")
        return {
            "environment": settings.ENVIRONMENT,
            "app_version": settings.APP_VERSION,
            "ready_for_release": all_passed,
            "checks": checks,
        }
