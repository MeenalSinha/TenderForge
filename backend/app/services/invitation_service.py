"""
Organisation Invitation Service — Phase 3 Enterprise Identity & Security.

Implements secure, single-use, time-limited invitation tokens for organisation membership.
Tokens are stored as SHA-256 digests (DR-11).
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.infrastructure.database.models import Invitation, Organization, User


class InvitationService:
    """Service for managing organisation invitations."""

    def __init__(self, db: Session):
        self.db = db

    def create_invitation(
        self,
        organization_id: str,
        email: str,
        role: str,
        invited_by_user_id: str,
        expires_in_hours: int = 72,
    ) -> tuple[Invitation, str]:
        """Create a new invitation and return the invitation record + plaintext token.

        Args:
            organization_id: Organisation to invite the user to
            email: Email address of the invitee
            role: Role to assign (Viewer, Author, Reviewer, Approver, Admin)
            invited_by_user_id: User ID of the inviter
            expires_in_hours: Token expiry time (default 72 hours)

        Returns:
            Tuple of (Invitation record, plaintext token)
            The plaintext token must be sent to the invitee; it cannot be recovered later.

        Raises:
            HTTPException 400: If email already has an active invitation
            HTTPException 404: If organization or inviter not found
        """
        # Verify organization exists
        org = self.db.query(Organization).filter(Organization.id == organization_id).first()
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found.",
            )

        # Verify inviter exists
        inviter = self.db.query(User).filter(User.id == invited_by_user_id).first()
        if not inviter:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inviting user not found.",
            )

        # Check for existing active invitation (not accepted, not revoked, not expired)
        now = datetime.now(timezone.utc)
        existing = (
            self.db.query(Invitation)
            .filter(
                Invitation.organization_id == organization_id,
                Invitation.email == email.lower().strip(),
                Invitation.accepted_at.is_(None),
                Invitation.revoked_at.is_(None),
                Invitation.expires_at > now,
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An active invitation already exists for this email.",
            )

        # Generate cryptographically random token
        plaintext_token = secrets.token_urlsafe(32)
        token_digest = hashlib.sha256(plaintext_token.encode()).hexdigest()

        # Create invitation record
        invitation = Invitation(
            organization_id=organization_id,
            email=email.lower().strip(),
            role=role,
            token_digest=token_digest,
            invited_by=invited_by_user_id,
            expires_at=now + timedelta(hours=expires_in_hours),
        )
        self.db.add(invitation)
        self.db.commit()
        self.db.refresh(invitation)

        return invitation, plaintext_token

    def accept_invitation(self, plaintext_token: str, user_id: str) -> Invitation:
        """Accept an invitation by token and assign the user to the organisation.

        Args:
            plaintext_token: The plaintext token sent to the invitee
            user_id: User ID of the accepting user (must match invitation email)

        Returns:
            The accepted Invitation record

        Raises:
            HTTPException 404: If token not found or already used/expired/revoked
            HTTPException 400: If email mismatch or other validation failure
        """
        # Hash the token to find the invitation
        token_digest = hashlib.sha256(plaintext_token.encode()).hexdigest()
        invitation = (
            self.db.query(Invitation)
            .filter(Invitation.token_digest == token_digest)
            .first()
        )

        if not invitation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invitation not found or invalid.",
            )

        # Verify invitation is still valid
        now = datetime.now(timezone.utc)

        # Normalize expires_at to aware datetime for comparison (SQLite may return naive)
        expires_at_aware = (
            invitation.expires_at.replace(tzinfo=timezone.utc)
            if invitation.expires_at.tzinfo is None
            else invitation.expires_at
        )

        if invitation.accepted_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This invitation has already been accepted.",
            )
        if invitation.revoked_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This invitation has been revoked.",
            )
        if expires_at_aware < now:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This invitation has expired.",
            )

        # Verify user email matches invitation email
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )
        if user.email.lower().strip() != invitation.email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email mismatch: this invitation was sent to a different address.",
            )

        # Mark invitation as accepted
        invitation.accepted_at = now
        self.db.commit()
        self.db.refresh(invitation)

        return invitation

    def revoke_invitation(self, invitation_id: str) -> Invitation:
        """Revoke an invitation (admin/inviter action).

        Args:
            invitation_id: Invitation ID to revoke

        Returns:
            The revoked Invitation record

        Raises:
            HTTPException 404: If invitation not found
            HTTPException 400: If invitation already accepted or revoked
        """
        invitation = (
            self.db.query(Invitation).filter(Invitation.id == invitation_id).first()
        )
        if not invitation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invitation not found.",
            )

        if invitation.accepted_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot revoke an accepted invitation.",
            )
        if invitation.revoked_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invitation is already revoked.",
            )

        invitation.revoked_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(invitation)

        return invitation

    def list_invitations(
        self,
        organization_id: str,
        include_expired: bool = False,
        include_accepted: bool = False,
        include_revoked: bool = False,
    ) -> list[Invitation]:
        """List invitations for an organisation with optional filters.

        Args:
            organization_id: Organisation ID to list invitations for
            include_expired: Include expired invitations
            include_accepted: Include accepted invitations
            include_revoked: Include revoked invitations

        Returns:
            List of Invitation records
        """
        query = self.db.query(Invitation).filter(
            Invitation.organization_id == organization_id
        )

        now = datetime.now(timezone.utc)

        # Apply filters
        if not include_accepted:
            query = query.filter(Invitation.accepted_at.is_(None))
        if not include_revoked:
            query = query.filter(Invitation.revoked_at.is_(None))
        if not include_expired:
            query = query.filter(Invitation.expires_at > now)

        return query.order_by(Invitation.created_at.desc()).all()

    def get_invitation(self, invitation_id: str) -> Optional[Invitation]:
        """Get a single invitation by ID.

        Args:
            invitation_id: Invitation ID

        Returns:
            Invitation record or None
        """
        return self.db.query(Invitation).filter(Invitation.id == invitation_id).first()
