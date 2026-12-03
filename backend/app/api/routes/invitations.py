"""
Organisation Invitation API Routes — Phase 3 Enterprise Identity & Security.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from backend.app.api.dependencies.tenant import resolve_organization
from backend.app.core.rbac import Role, authenticate_user, require_role
from backend.app.infrastructure.database.session import get_db
from backend.app.services.invitation_service import InvitationService

router = APIRouter(
    prefix="/invitations",
    tags=["invitations"],
    dependencies=[Depends(authenticate_user)],
)


class CreateInvitationRequest(BaseModel):
    """Request to create a new organisation invitation."""

    organization_id: str = Field(..., description="Organisation ID to invite the user to")
    email: EmailStr = Field(..., description="Email address of the invitee")
    role: str = Field(
        ...,
        description="Role to assign (Viewer, Author, Reviewer, Approver, Admin)",
    )
    expires_in_hours: int = Field(default=72, ge=1, le=168, description="Token expiry time (1-168 hours)")


class InvitationResponse(BaseModel):
    """Invitation record response."""

    id: str
    organization_id: str
    email: str
    role: str
    invited_by: str
    expires_at: str
    accepted_at: Optional[str] = None
    revoked_at: Optional[str] = None
    created_at: str

    class Config:
        from_attributes = True


class CreateInvitationResponse(BaseModel):
    """Response after creating an invitation (includes plaintext token)."""

    invitation: InvitationResponse
    token: str = Field(..., description="Plaintext invitation token (single use, cannot be recovered)")


class AcceptInvitationRequest(BaseModel):
    """Request to accept an invitation."""

    token: str = Field(..., description="Plaintext invitation token")


@router.post("/", response_model=CreateInvitationResponse, status_code=status.HTTP_201_CREATED)
def create_invitation(
    request: CreateInvitationRequest,
    principal: dict = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    """Create a new organisation invitation (Admin only).

    The plaintext token is returned once and cannot be recovered.
    Send it to the invitee via email or other secure channel.
    """
    # Verify principal is a member of the target organization
    resolve_organization(db, principal, request.organization_id)

    service = InvitationService(db)
    invitation, token = service.create_invitation(
        organization_id=request.organization_id,
        email=request.email,
        role=request.role,
        invited_by_user_id=principal["user_id"],
        expires_in_hours=request.expires_in_hours,
    )

    return CreateInvitationResponse(
        invitation=InvitationResponse.model_validate(invitation),
        token=token,
    )


@router.post("/accept", response_model=InvitationResponse)
def accept_invitation(
    request: AcceptInvitationRequest,
    principal: dict = Depends(authenticate_user),
    db: Session = Depends(get_db),
):
    """Accept an invitation using the plaintext token.

    The accepting user's email must match the invitation email.
    """
    service = InvitationService(db)
    invitation = service.accept_invitation(
        plaintext_token=request.token,
        user_id=principal["user_id"],
    )

    return InvitationResponse.model_validate(invitation)


@router.delete("/{invitation_id}", response_model=InvitationResponse)
def revoke_invitation(
    invitation_id: str,
    principal: dict = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    """Revoke an invitation (Admin only).

    Cannot revoke an already-accepted invitation.
    """
    service = InvitationService(db)

    # Get invitation to verify org membership
    invitation = service.get_invitation(invitation_id)
    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found.",
        )

    # Verify principal is a member of the invitation's organization
    resolve_organization(db, principal, invitation.organization_id)

    # Revoke
    revoked_invitation = service.revoke_invitation(invitation_id)
    return InvitationResponse.model_validate(revoked_invitation)


@router.get("/", response_model=list[InvitationResponse])
def list_invitations(
    organization_id: str,
    include_expired: bool = False,
    include_accepted: bool = False,
    include_revoked: bool = False,
    principal: dict = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    """List invitations for an organisation (Admin only)."""
    # Verify principal is a member of the organization
    resolve_organization(db, principal, organization_id)

    service = InvitationService(db)
    invitations = service.list_invitations(
        organization_id=organization_id,
        include_expired=include_expired,
        include_accepted=include_accepted,
        include_revoked=include_revoked,
    )

    return [InvitationResponse.model_validate(inv) for inv in invitations]


@router.get("/{invitation_id}", response_model=InvitationResponse)
def get_invitation(
    invitation_id: str,
    principal: dict = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    """Get a single invitation by ID (Admin only)."""
    service = InvitationService(db)
    invitation = service.get_invitation(invitation_id)

    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found.",
        )

    # Verify principal is a member of the invitation's organization
    resolve_organization(db, principal, invitation.organization_id)

    return InvitationResponse.model_validate(invitation)
