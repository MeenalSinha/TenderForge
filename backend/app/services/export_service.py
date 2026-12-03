"""
Final Bid Package Export Service for TenderForge.
Generates submission-ready bundles containing DOCX proposals, XLSX compliance matrices, and audit certificates.
"""

from __future__ import annotations

import hashlib
import json
import os
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.errors import EntityNotFoundError, SecurityError
from backend.app.core.logging import get_logger
from backend.app.infrastructure.database.models import (
    BidAudit,
    BidHandoverRecord,
    BidPackage,
    BidPackageArtifact,
    BidRisk,
    ClaimLineage,
    CompanyEvidence,
    ComplianceMatrix,
    FinancialProposal,
    HumanApproval,
    Proposal,
    Tender,
    TenderAmendment,
    Workspace,
)
from backend.app.services.approval_service import ApprovalService
from backend.app.services.compliance_service import ComplianceService
from backend.app.services.proposal_service import ProposalService

logger = get_logger("export_service")


class ExportService:
    """Packages proposal deliverables, compliance matrices, audit reports, and human certificates into ZIP bundles."""

    def __init__(
        self,
        approval_service: Optional[ApprovalService] = None,
        compliance_service: Optional[ComplianceService] = None,
        proposal_service: Optional[ProposalService] = None,
    ):
        self.approval_service = approval_service or ApprovalService()
        self.compliance_service = compliance_service or ComplianceService()
        self.proposal_service = proposal_service or ProposalService()

    def generate_compliance_xlsx(self, matrix: ComplianceMatrix, output_path: Path) -> str:
        """Generate a formatted Excel (.xlsx) compliance matrix workbook using openpyxl."""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Compliance Matrix"

        # Styles
        header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        border = Border(
            left=Side(style="thin", color="CBD5E1"),
            right=Side(style="thin", color="CBD5E1"),
            top=Side(style="thin", color="CBD5E1"),
            bottom=Side(style="thin", color="CBD5E1"),
        )

        headers = [
            "Category",
            "Classification",
            "Requirement Description",
            "Source Page",
            "Compliance Status",
            "Risk Level",
            "Evidence Summary",
            "Required Remedial Action",
        ]
        ws.append(headers)

        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        # Status fills
        green_fill = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
        red_fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
        yellow_fill = PatternFill(start_color="FEF9C3", end_color="FEF9C3", fill_type="solid")

        for item in matrix.items:
            status = item.get("status", "")
            row = [
                str(item.get("category", "")).upper(),
                str(item.get("classification", "")).capitalize(),
                item.get("description", ""),
                item.get("source_page", "N/A"),
                status,
                item.get("risk_level", "Medium"),
                item.get("evidence_summary", "None"),
                item.get("action_required") or "None",
            ]
            ws.append(row)
            current_row = ws.max_row

            # Apply styling
            for col_idx in range(1, len(headers) + 1):
                c = ws.cell(row=current_row, column=col_idx)
                c.border = border
                c.alignment = Alignment(vertical="center", wrap_text=True)

            status_cell = ws.cell(row=current_row, column=5)
            if status == "Compliant":
                status_cell.fill = green_fill
            elif status == "Non-Compliant":
                status_cell.fill = red_fill
            else:
                status_cell.fill = yellow_fill

        # Adjust column widths
        ws.column_dimensions["A"].width = 16
        ws.column_dimensions["B"].width = 16
        ws.column_dimensions["C"].width = 45
        ws.column_dimensions["D"].width = 12
        ws.column_dimensions["E"].width = 20
        ws.column_dimensions["F"].width = 14
        ws.column_dimensions["G"].width = 35
        ws.column_dimensions["H"].width = 35

        wb.save(str(output_path))
        return str(output_path)

    def export_bid_package(
        self,
        db: Session,
        tender_id: str,
        proposal_id: str,
        require_human_approval: bool = True,
    ) -> str:
        """Create a complete submission-ready ZIP bundle."""
        tender = db.query(Tender).filter(Tender.id == tender_id).first()
        if not tender:
            raise EntityNotFoundError(f"Tender '{tender_id}' not found.")

        proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
        if not proposal:
            raise EntityNotFoundError(f"Proposal '{proposal_id}' not found.")

        # Human Approval Enforcement Gate
        approval = db.query(HumanApproval).filter(
            HumanApproval.proposal_id == proposal_id,
            HumanApproval.decision == "Approved",
        ).first()

        if require_human_approval and not approval:
            raise SecurityError(
                f"Bid Package submission blocked: Proposal '{proposal_id}' has not received mandatory human sign-off."
            )

        matrix = self.compliance_service.get_latest_matrix(db, tender_id)
        audit = db.query(BidAudit).filter(
            BidAudit.proposal_id == proposal_id
        ).order_by(BidAudit.created_at.desc()).first()

        # Output directory
        export_dir = Path(settings.STORAGE_LOCAL_PATH) / "exports"
        export_dir.mkdir(parents=True, exist_ok=True)
        zip_path = export_dir / f"bid_package_{tender.reference_number or tender.id}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.zip"

        with zipfile.ZipFile(str(zip_path), "w", zipfile.ZIP_DEFLATED) as zip_file:
            # 1. Proposal DOCX
            if proposal.docx_file_path and os.path.exists(proposal.docx_file_path):
                zip_file.write(proposal.docx_file_path, arcname=f"01_Technical_Proposal_v{proposal.current_version}.docx")

            # 2. Compliance Matrix XLSX
            if matrix:
                xlsx_temp = export_dir / f"compliance_matrix_{tender_id}.xlsx"
                self.generate_compliance_xlsx(matrix, xlsx_temp)
                zip_file.write(str(xlsx_temp), arcname="02_Compliance_Matrix.xlsx")
                if xlsx_temp.exists():
                    os.remove(xlsx_temp)

            # 3. Independent Bid Audit Report
            if audit:
                audit_summary = (
                    f"TENDERFORGE INDEPENDENT BID AUDIT REPORT\n"
                    f"{'='*50}\n"
                    f"Tender Reference : {tender.reference_number or 'N/A'}\n"
                    f"Proposal Title   : {proposal.title}\n"
                    f"Auditor ID       : {audit.auditor_id}\n"
                    f"Audit Verdict    : {audit.verdict}\n"
                    f"Readiness Score  : {audit.readiness_score} / 100.0\n"
                    f"Claims Audited   : Total={audit.total_claims}, Verified={audit.verified_claims}, Unsupported={audit.unsupported_claims}, Contradicted={audit.contradicted_claims}\n\n"
                    f"FINDINGS BREAKDOWN:\n"
                    f"{'-'*50}\n"
                )
                for f in audit.findings:
                    audit_summary += f"[{f.get('severity')}] {f.get('category')} - {f.get('section')}\n  Claim: {f.get('claim_text')}\n  Issue: {f.get('description')}\n  Action: {f.get('recommendation')}\n\n"
                zip_file.writestr("03_Independent_Bid_Audit_Report.txt", audit_summary)

            # 4. Human Sign-Off Certificate
            if approval:
                cert = {
                    "certificate_title": "TenderForge Digital Sign-Off Certificate",
                    "tender_id": tender.id,
                    "tender_title": tender.title,
                    "reference_number": tender.reference_number,
                    "proposal_id": proposal.id,
                    "approval_decision": approval.decision,
                    "authorized_user": {
                        "user_id": approval.user_id,
                        "name": approval.user_name,
                        "role": approval.user_role,
                    },
                    "decision_timestamp": approval.created_at.isoformat(),
                    "comments": approval.comments,
                    "cryptographic_signature_hash": approval.signature_hash,
                    "verification_algorithm": "SHA-256",
                }
                zip_file.writestr("04_Human_Sign_Off_Certificate.json", json.dumps(cert, indent=2))

        logger.info(f"Generated bid package bundle for tender {tender_id} at {zip_path}")
        return str(zip_path)

    @staticmethod
    def _sha256_bytes(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    def generate_validated_bid_package(
        self,
        db: Session,
        tender_id: str,
        user_id: str,
    ) -> BidPackage:
        """Run deterministic readiness gate, build tamper-evident ZIP, and persist manifest."""
        from backend.app.services.bid_readiness_service import BidReadinessService

        readiness = BidReadinessService().assess_readiness(
            db=db, tender_id=tender_id, assessed_by_user_id=user_id
        )
        if readiness.overall_status == "BLOCKED":
            raise SecurityError(
                f"Bid package generation blocked by readiness gate: {'; '.join(readiness.blocking_reasons)}"
            )

        tender = db.query(Tender).filter(Tender.id == tender_id).first()
        ws = db.query(Workspace).filter(Workspace.id == tender.workspace_id).first()
        proposal = db.query(Proposal).filter(Proposal.id == readiness.proposal_id).first()
        if not tender or not ws or not proposal:
            raise EntityNotFoundError("Tender, workspace, or proposal not found.")

        max_ver = (
            db.query(func.max(BidPackage.package_version))
            .filter(BidPackage.tender_id == tender_id)
            .scalar()
        )
        pkg_version = int(max_ver or 0) + 1

        # Supersede prior non-revoked packages
        db.query(BidPackage).filter(
            BidPackage.tender_id == tender_id,
            BidPackage.status.in_(["GENERATED", "READY"]),
        ).update({"status": "SUPERSEDED"})

        rel_key = f"exports/{ws.organization_id}/{tender_id}/package_v{pkg_version}.zip"
        pkg_path = Path(settings.STORAGE_LOCAL_PATH) / rel_key
        pkg_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = pkg_path.with_suffix(".zip.tmp")

        artifacts_meta: List[Dict[str, Any]] = []
        matrix = self.compliance_service.get_latest_matrix(db, tender_id)
        audit = (
            db.query(BidAudit)
            .filter(BidAudit.proposal_id == proposal.id)
            .order_by(BidAudit.created_at.desc())
            .first()
        )
        approval = (
            db.query(HumanApproval)
            .filter(HumanApproval.proposal_id == proposal.id, HumanApproval.decision == "Approved")
            .order_by(HumanApproval.created_at.desc())
            .first()
        )
        if not approval:
            raise SecurityError("Mandatory human approval missing for bid package generation.")
        fin = (
            db.query(FinancialProposal)
            .filter(FinancialProposal.tender_id == tender_id)
            .order_by(FinancialProposal.created_at.desc())
            .first()
        )
        risks = db.query(BidRisk).filter(BidRisk.tender_id == tender_id).all()
        amendments = db.query(TenderAmendment).filter(TenderAmendment.tender_id == tender_id).all()
        lineages = db.query(ClaimLineage).filter(ClaimLineage.proposal_id == proposal.id).all()
        evidence_ids = [lin.evidence_id for lin in lineages if lin.evidence_id]
        evidences = (
            db.query(CompanyEvidence).filter(CompanyEvidence.id.in_(evidence_ids)).all()
            if evidence_ids
            else []
        )

        try:
            with zipfile.ZipFile(str(tmp_path), "w", zipfile.ZIP_DEFLATED) as zf:
                def _write_bytes(name: str, art_type: str, raw: bytes, src_id: Optional[str] = None) -> None:
                    zf.writestr(name, raw)
                    artifacts_meta.append(
                        {
                            "artifact_name": name,
                            "artifact_type": art_type,
                            "size_bytes": len(raw),
                            "sha256_hash": self._sha256_bytes(raw),
                            "source_record_id": src_id,
                        }
                    )

                if proposal.docx_file_path and os.path.exists(proposal.docx_file_path):
                    _write_bytes(
                        f"01_Technical_Proposal_v{proposal.current_version}.docx",
                        "proposal_docx",
                        Path(proposal.docx_file_path).read_bytes(),
                        proposal.id,
                    )
                else:
                    _write_bytes(
                        f"01_Technical_Proposal_v{proposal.current_version}.json",
                        "proposal_structured",
                        json.dumps(
                            {
                                "proposal_id": proposal.id,
                                "title": proposal.title,
                                "version": proposal.current_version,
                                "executive_summary": proposal.executive_summary,
                                "sections": [
                                    {"number": s.section_number, "title": s.title, "content": s.content}
                                    for s in proposal.sections
                                ],
                            },
                            sort_keys=True,
                            indent=2,
                        ).encode("utf-8"),
                        proposal.id,
                    )

                if matrix:
                    xlsx_tmp = pkg_path.parent / f"_compliance_{tender_id}_{pkg_version}.xlsx"
                    try:
                        self.generate_compliance_xlsx(matrix, xlsx_tmp)
                        _write_bytes("02_Compliance_Matrix.xlsx", "compliance_xlsx", xlsx_tmp.read_bytes(), matrix.id)
                    finally:
                        if xlsx_tmp.exists():
                            xlsx_tmp.unlink()

                if audit:
                    _write_bytes(
                        "03_Independent_Bid_Audit_Report.json",
                        "audit_report",
                        json.dumps(
                            {"verdict": audit.verdict, "readiness_score": audit.readiness_score, "findings": audit.findings},
                            sort_keys=True,
                            indent=2,
                        ).encode("utf-8"),
                        audit.id,
                    )

                _write_bytes(
                    "04_Human_Sign_Off_Certificate.json",
                    "approval_certificate",
                    json.dumps(
                        {
                            "decision": approval.decision,
                            "user_id": approval.user_id,
                            "user_name": approval.user_name,
                            "user_role": approval.user_role,
                            "proposal_version": proposal.current_version,
                            "signature_hash": approval.signature_hash,
                            "timestamp": approval.created_at.isoformat(),
                        },
                        sort_keys=True,
                        indent=2,
                    ).encode("utf-8"),
                    approval.id,
                )

                if fin:
                    _write_bytes(
                        "05_Financial_BOQ_Summary.json",
                        "financial_boq",
                        json.dumps(
                            {
                                "currency": fin.currency,
                                "subtotal": fin.subtotal,
                                "total_price": fin.total_price,
                                "line_items": [
                                    {
                                        "item_code": it.item_code,
                                        "description": it.description,
                                        "quantity": it.quantity,
                                        "unit_price": it.unit_price,
                                        "line_total": it.line_total,
                                    }
                                    for it in fin.line_items
                                ],
                            },
                            sort_keys=True,
                            indent=2,
                        ).encode("utf-8"),
                        fin.id,
                    )

                _write_bytes(
                    "06_Risk_And_Amendment_Register.json",
                    "risk_amendment_register",
                    json.dumps(
                        {
                            "risks": [{"id": r.id, "title": r.title, "level": r.risk_level, "status": r.status} for r in risks],
                            "amendments": [{"id": a.id, "number": a.amendment_number, "materiality": a.materiality} for a in amendments],
                        },
                        sort_keys=True,
                        indent=2,
                    ).encode("utf-8"),
                    tender.id,
                )

                _write_bytes(
                    "07_Bid_Readiness_Report.json",
                    "readiness_report",
                    json.dumps(
                        {
                            "assessment_id": readiness.id,
                            "overall_status": readiness.overall_status,
                            "passed_checks": readiness.passed_checks,
                            "warnings": readiness.warnings,
                        },
                        sort_keys=True,
                        indent=2,
                    ).encode("utf-8"),
                    readiness.id,
                )

                _write_bytes(
                    "08_Evidence_And_Citation_Manifest.json",
                    "evidence_manifest",
                    json.dumps(
                        {
                            "claim_lineages": [
                                {
                                    "id": lin.id,
                                    "claim_text": lin.claim_text,
                                    "evidence_id": lin.evidence_id,
                                    "approval_status": lin.approval_status,
                                }
                                for lin in lineages
                            ],
                            "evidence_records": [
                                {
                                    "id": ev.id,
                                    "title": ev.title,
                                    "status": ev.status,
                                    "reference_number": ev.reference_number,
                                }
                                for ev in evidences
                            ],
                        },
                        sort_keys=True,
                        indent=2,
                    ).encode("utf-8"),
                    proposal.id,
                )

                manifest_payload = {
                    "tender_id": tender.id,
                    "organization_id": ws.organization_id,
                    "workspace_id": ws.id,
                    "proposal_id": proposal.id,
                    "proposal_version": proposal.current_version,
                    "readiness_assessment_id": readiness.id,
                    "package_version": pkg_version,
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                    "artifacts": artifacts_meta,
                }
                manifest_bytes = json.dumps(manifest_payload, sort_keys=True, indent=2).encode("utf-8")
                manifest_sha256 = self._sha256_bytes(manifest_bytes)
                zf.writestr("manifest.json", manifest_bytes)

            os.replace(tmp_path, pkg_path)
        finally:
            if tmp_path.exists():
                tmp_path.unlink()

        archive_sha256 = self._sha256_bytes(pkg_path.read_bytes())

        pkg = BidPackage(
            tender_id=tender.id,
            organization_id=ws.organization_id,
            workspace_id=ws.id,
            proposal_id=proposal.id,
            proposal_version=proposal.current_version,
            readiness_assessment_id=readiness.id,
            package_version=pkg_version,
            status="GENERATED",
            storage_key=rel_key,
            archive_sha256=archive_sha256,
            manifest_sha256=manifest_sha256,
            manifest_json=manifest_payload,
            generated_by_user_id=user_id,
        )
        db.add(pkg)
        db.flush()

        for art in artifacts_meta:
            db.add(BidPackageArtifact(package_id=pkg.id, **art))

        db.commit()
        db.refresh(pkg)
        return pkg

    def verify_package(self, db: Session, package_id: str) -> Dict[str, Any]:
        """Verify archive SHA-256, manifest hash, ZIP structure, and every artifact hash inside the ZIP."""
        pkg = db.query(BidPackage).filter(BidPackage.id == package_id).first()
        if not pkg:
            raise EntityNotFoundError(f"BidPackage '{package_id}' not found.")

        pkg_path = Path(settings.STORAGE_LOCAL_PATH) / pkg.storage_key
        if not pkg_path.exists():
            return {"package_id": pkg.id, "valid": False, "reason": "Package archive file missing on storage."}

        actual_archive_sha = self._sha256_bytes(pkg_path.read_bytes())
        if actual_archive_sha != pkg.archive_sha256:
            return {
                "package_id": pkg.id,
                "valid": False,
                "reason": "Archive SHA-256 mismatch (tampering or corruption detected).",
            }

        try:
            with zipfile.ZipFile(str(pkg_path), "r") as zf:
                names = zf.namelist()
                if not names:
                    return {"package_id": pkg.id, "valid": False, "reason": "Archive is empty."}
                if len(names) != len(set(names)):
                    return {"package_id": pkg.id, "valid": False, "reason": "Duplicate archive entries detected."}
                for entry_name in names:
                    if ".." in entry_name or entry_name.startswith("/") or "\\" in entry_name:
                        return {"package_id": pkg.id, "valid": False, "reason": f"Unsafe archive path '{entry_name}'."}
                if "manifest.json" not in names:
                    return {"package_id": pkg.id, "valid": False, "reason": "manifest.json missing from archive."}

                manifest_bytes = zf.read("manifest.json")
                if self._sha256_bytes(manifest_bytes) != pkg.manifest_sha256:
                    return {"package_id": pkg.id, "valid": False, "reason": "Manifest SHA-256 mismatch."}
                manifest = json.loads(manifest_bytes.decode("utf-8"))

                if (
                    manifest.get("tender_id") != pkg.tender_id
                    or manifest.get("organization_id") != pkg.organization_id
                    or manifest.get("proposal_version") != pkg.proposal_version
                    or manifest.get("readiness_assessment_id") != pkg.readiness_assessment_id
                ):
                    return {"package_id": pkg.id, "valid": False, "reason": "Manifest metadata mismatch with package record."}

                expected_names = {"manifest.json"}
                for art in manifest.get("artifacts", []):
                    name = art["artifact_name"]
                    expected_names.add(name)
                    if name not in names:
                        return {"package_id": pkg.id, "valid": False, "reason": f"Missing artifact '{name}'."}
                    if self._sha256_bytes(zf.read(name)) != art["sha256_hash"]:
                        return {"package_id": pkg.id, "valid": False, "reason": f"Artifact hash mismatch for '{name}'."}

                extra_files = set(names) - expected_names
                if extra_files:
                    return {
                        "package_id": pkg.id,
                        "valid": False,
                        "reason": f"Unexpected unreferenced archive entries: {sorted(extra_files)}",
                    }
        except (zipfile.BadZipFile, json.JSONDecodeError, KeyError, OSError) as exc:
            return {"package_id": pkg.id, "valid": False, "reason": f"Malformed or corrupted package archive: {exc}"}

        return {
            "package_id": pkg.id,
            "status": pkg.status,
            "valid": True,
            "archive_sha256": pkg.archive_sha256,
            "manifest_sha256": pkg.manifest_sha256,
            "note": "Cryptographic verification confirms package contents have not changed since generation; it does not establish original author authenticity or external buyer receipt.",
        }

    def record_handover(
        self,
        db: Session,
        package_id: str,
        user_id: str,
        recipient_name: str,
        handover_channel: str,
        notes: Optional[str] = None,
    ) -> BidHandoverRecord:
        """Record explicit human handover acknowledgement (never automatic external submission)."""
        pkg = db.query(BidPackage).filter(BidPackage.id == package_id).first()
        if not pkg:
            raise EntityNotFoundError(f"BidPackage '{package_id}' not found.")
        if pkg.status in ("REVOKED", "SUPERSEDED", "HANDED_OVER"):
            raise SecurityError(f"Cannot hand over package in status '{pkg.status}'.")

        verification = self.verify_package(db, package_id)
        if not verification.get("valid"):
            raise SecurityError(f"Handover blocked: package integrity check failed ({verification.get('reason')}).")

        pkg.status = "HANDED_OVER"
        record = BidHandoverRecord(
            package_id=pkg.id,
            tender_id=pkg.tender_id,
            organization_id=pkg.organization_id,
            handed_over_by_user_id=user_id,
            recipient_name=recipient_name,
            handover_channel=handover_channel,
            acknowledgement_notes=notes,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def revoke_package(self, db: Session, package_id: str, reason: str) -> BidPackage:
        from backend.app.services.governance_service import GovernanceService

        pkg = db.query(BidPackage).filter(BidPackage.id == package_id).first()
        if not pkg:
            raise EntityNotFoundError(f"BidPackage '{package_id}' not found.")
        GovernanceService.assert_not_under_legal_hold(db, pkg.organization_id, "bid_package", pkg.id)
        GovernanceService.assert_not_under_legal_hold(db, pkg.organization_id, "tender", pkg.tender_id)
        if pkg.status == "REVOKED":
            raise SecurityError("Package is already revoked.")
        pkg.status = "REVOKED"
        pkg.revoked_reason = reason
        db.commit()
        db.refresh(pkg)
        return pkg
