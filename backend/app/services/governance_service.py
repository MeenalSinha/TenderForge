"""Phase 17: Advanced Enterprise Governance, Segregation of Duties, Hash-Chained Audit & Legal Holds."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.core.errors import EntityNotFoundError, SecurityError
from backend.app.infrastructure.database.models import (
    CompanyEvidence,
    ComplianceControlMapping,
    GovernanceAuditEvent,
    GovernancePolicy,
    LegalHold,
    OrganizationMember,
    RoleDelegation,
)

VALID_CONTROL_LAYERS = {"technical_control", "org_policy", "uploaded_evidence", "human_attestation"}


class GovernanceService:
    """Versioned governance policies, SoD enforcement, hash-chained audit logs, and legal holds."""

    @staticmethod
    def _compute_event_hash(
        prev_hash: str,
        organization_id: str,
        actor_user_id: Optional[str],
        action: str,
        resource_type: str,
        resource_id: str,
        before_values: Any,
        after_values: Any,
        reason: Optional[str],
        correlation_id: Optional[str] = None,
    ) -> str:
        payload = json.dumps(
            {
                "prev": prev_hash,
                "org": organization_id,
                "actor": actor_user_id,
                "action": action,
                "rtype": resource_type,
                "rid": resource_id,
                "before": before_values,
                "after": after_values,
                "reason": reason,
                "corr": correlation_id,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def record_audit_event(
        self,
        db: Session,
        organization_id: str,
        actor_user_id: Optional[str],
        action: str,
        resource_type: str,
        resource_id: str,
        before_values: Optional[Dict[str, Any]] = None,
        after_values: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        reason: Optional[str] = None,
        commit: bool = True,
    ) -> GovernanceAuditEvent:
        last = (
            db.query(GovernanceAuditEvent)
            .filter(GovernanceAuditEvent.organization_id == organization_id)
            .order_by(GovernanceAuditEvent.created_at.desc(), GovernanceAuditEvent.id.desc())
            .first()
        )
        prev_hash = last.event_hash if last else ("0" * 64)
        ev_hash = self._compute_event_hash(
            prev_hash,
            organization_id,
            actor_user_id,
            action,
            resource_type,
            resource_id,
            before_values,
            after_values,
            reason,
            correlation_id,
        )
        ev = GovernanceAuditEvent(
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            before_values=before_values,
            after_values=after_values,
            correlation_id=correlation_id,
            reason=reason,
            prev_event_hash=prev_hash,
            event_hash=ev_hash,
        )
        db.add(ev)
        if commit:
            db.commit()
            db.refresh(ev)
        return ev

    def verify_audit_chain(self, db: Session, organization_id: str) -> Dict[str, Any]:
        events = (
            db.query(GovernanceAuditEvent)
            .filter(GovernanceAuditEvent.organization_id == organization_id)
            .order_by(GovernanceAuditEvent.created_at.asc(), GovernanceAuditEvent.id.asc())
            .all()
        )
        expected_prev = "0" * 64
        for idx, ev in enumerate(events):
            if ev.prev_event_hash != expected_prev:
                return {"valid": False, "checked_events": idx + 1, "broken_event_id": ev.id, "reason": "Previous hash link mismatch."}
            recomputed = self._compute_event_hash(
                ev.prev_event_hash,
                ev.organization_id,
                ev.actor_user_id,
                ev.action,
                ev.resource_type,
                ev.resource_id,
                ev.before_values,
                ev.after_values,
                ev.reason,
                ev.correlation_id,
            )
            if recomputed != ev.event_hash:
                return {"valid": False, "checked_events": idx + 1, "broken_event_id": ev.id, "reason": "Event payload hash mismatch."}
            expected_prev = ev.event_hash
        return {"valid": True, "checked_events": len(events)}

    def upsert_policy(
        self,
        db: Session,
        organization_id: str,
        policy_name: str,
        rules: Dict[str, Any],
        user_id: str,
        change_reason: str,
    ) -> GovernancePolicy:
        if not isinstance(rules, dict) or not rules:
            raise ValueError("Policy rules must be a non-empty JSON object.")
        if "min_approvers" in rules and (not isinstance(rules["min_approvers"], int) or rules["min_approvers"] < 1):
            raise ValueError("min_approvers must be an integer >= 1.")
        if "retention_days" in rules and (not isinstance(rules["retention_days"], int) or rules["retention_days"] < 1):
            raise ValueError("retention_days must be an integer >= 1.")
        prev = (
            db.query(GovernancePolicy)
            .filter(
                GovernancePolicy.organization_id == organization_id,
                GovernancePolicy.policy_name == policy_name,
                GovernancePolicy.is_active.is_(True),
            )
            .first()
        )
        max_ver = (
            db.query(func.max(GovernancePolicy.version_number))
            .filter(GovernancePolicy.organization_id == organization_id, GovernancePolicy.policy_name == policy_name)
            .scalar()
        )
        prev_rules = prev.rules_json if prev else None
        if prev:
            prev.is_active = False

        pol = GovernancePolicy(
            organization_id=organization_id,
            policy_name=policy_name,
            version_number=int(max_ver or 0) + 1,
            rules_json=rules,
            is_active=True,
            changed_by_user_id=user_id,
            change_reason=change_reason,
        )
        db.add(pol)
        db.flush()
        self.record_audit_event(
            db=db,
            organization_id=organization_id,
            actor_user_id=user_id,
            action="policy_updated",
            resource_type="governance_policy",
            resource_id=pol.id,
            before_values=prev_rules,
            after_values=rules,
            reason=change_reason,
            commit=False,
        )
        db.commit()
        db.refresh(pol)
        return pol

    @staticmethod
    def enforce_segregation_of_duties(actor_user_id: str, creator_user_id: Optional[str], action_label: str) -> None:
        if creator_user_id and actor_user_id == creator_user_id:
            raise SecurityError(f"Segregation-of-duties violation: user '{actor_user_id}' cannot self-approve '{action_label}'.")

    def create_delegation(
        self,
        db: Session,
        organization_id: str,
        delegator_user_id: str,
        delegate_user_id: str,
        delegated_role: str,
        scope: str,
        expires_at: datetime,
    ) -> RoleDelegation:
        if delegator_user_id == delegate_user_id:
            raise ValueError("Cannot delegate role to yourself.")
        from backend.app.core.rbac import Role

        valid_roles = {r.value for r in Role}
        if delegated_role not in valid_roles:
            raise ValueError(f"Invalid delegated_role '{delegated_role}'. Must be one of {sorted(valid_roles)}.")
        member = (
            db.query(OrganizationMember)
            .filter(
                OrganizationMember.organization_id == organization_id,
                OrganizationMember.user_id == delegate_user_id,
                OrganizationMember.status == "active",
            )
            .first()
        )
        if not member:
            raise ValueError("Delegate user must be an active member of the organization.")
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        exp_naive = expires_at.replace(tzinfo=None) if expires_at.tzinfo else expires_at
        if exp_naive <= now:
            raise ValueError("Delegation expires_at must be in the future.")
        rec = RoleDelegation(
            organization_id=organization_id,
            delegator_user_id=delegator_user_id,
            delegate_user_id=delegate_user_id,
            delegated_role=delegated_role,
            scope=scope,
            starts_at=now,
            expires_at=exp_naive,
        )
        db.add(rec)
        db.flush()
        self.record_audit_event(
            db=db,
            organization_id=organization_id,
            actor_user_id=delegator_user_id,
            action="role_delegated",
            resource_type="role_delegation",
            resource_id=rec.id,
            after_values={"delegate": delegate_user_id, "role": delegated_role, "scope": scope},
            commit=False,
        )
        db.commit()
        db.refresh(rec)
        return rec

    def place_legal_hold(
        self,
        db: Session,
        organization_id: str,
        resource_type: str,
        resource_id: str,
        reason: str,
        user_id: str,
    ) -> LegalHold:
        hold = LegalHold(
            organization_id=organization_id,
            resource_type=resource_type,
            resource_id=resource_id,
            reason=reason,
            is_active=True,
            placed_by_user_id=user_id,
        )
        db.add(hold)
        db.flush()
        self.record_audit_event(
            db=db,
            organization_id=organization_id,
            actor_user_id=user_id,
            action="legal_hold_placed",
            resource_type=resource_type,
            resource_id=resource_id,
            reason=reason,
            commit=False,
        )
        db.commit()
        db.refresh(hold)
        return hold

    def release_legal_hold(self, db: Session, hold_id: str, organization_id: str, user_id: str) -> LegalHold:
        hold = db.query(LegalHold).filter(LegalHold.id == hold_id, LegalHold.organization_id == organization_id).first()
        if not hold:
            raise EntityNotFoundError("Legal hold not found.")
        hold.is_active = False
        hold.released_by_user_id = user_id
        hold.released_at = datetime.now(timezone.utc).replace(tzinfo=None)
        self.record_audit_event(
            db=db,
            organization_id=organization_id,
            actor_user_id=user_id,
            action="legal_hold_released",
            resource_type=hold.resource_type,
            resource_id=hold.resource_id,
            commit=False,
        )
        db.commit()
        db.refresh(hold)
        return hold

    @staticmethod
    def assert_not_under_legal_hold(db: Session, organization_id: str, resource_type: str, resource_id: str) -> None:
        active = (
            db.query(LegalHold)
            .filter(
                LegalHold.organization_id == organization_id,
                LegalHold.resource_type == resource_type,
                LegalHold.resource_id == resource_id,
                LegalHold.is_active.is_(True),
            )
            .first()
        )
        if active:
            raise SecurityError(f"Operation blocked: {resource_type} '{resource_id}' is under active legal hold ({active.id}).")

    def map_compliance_control(
        self,
        db: Session,
        organization_id: str,
        framework: str,
        control_id: str,
        control_title: str,
        control_layer: str,
        status: str = "mapped",
        evidence_id: Optional[str] = None,
        attested_by_user_id: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> ComplianceControlMapping:
        if control_layer not in VALID_CONTROL_LAYERS:
            raise ValueError(f"control_layer must be one of {sorted(VALID_CONTROL_LAYERS)}")
        if evidence_id:
            ev = (
                db.query(CompanyEvidence)
                .filter(CompanyEvidence.id == evidence_id, CompanyEvidence.organization_id == organization_id)
                .first()
            )
            if not ev:
                raise SecurityError("Evidence record not found for this organization.")
        rec = ComplianceControlMapping(
            organization_id=organization_id,
            framework=framework,
            control_id=control_id,
            control_title=control_title,
            control_layer=control_layer,
            status=status,
            evidence_id=evidence_id,
            attested_by_user_id=attested_by_user_id,
            notes=notes,
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        return rec
