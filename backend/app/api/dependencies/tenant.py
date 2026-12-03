"""
Tenant membership resolution for multi-tenancy enforcement.

Verifies that an authenticated principal is a member of the requested
organization or workspace before granting access to tenant-scoped resources.
"""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.infrastructure.database.models import OrganizationMember, Workspace


def resolve_organization(
    db: Session,
    principal: dict,
    organization_id: str,
) -> str:
    """Verify the principal is a member of the requested organization.

    Args:
        db: Database session
        principal: Authenticated user principal (from authenticate_user)
        organization_id: Organization ID to verify membership for

    Returns:
        organization_id if valid

    Raises:
        HTTPException 404 if not a member (never 403 to avoid existence leaks)
    """
    user_id = principal.get("user_id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    # Query: is principal.user_id a member of organization_id?
    member = (
        db.query(OrganizationMember)
        .filter(
            OrganizationMember.user_id == user_id,
            OrganizationMember.organization_id == organization_id,
        )
        .first()
    )

    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found or access denied.",
        )

    # Suspended members lose access immediately (DR-09)
    if member.status != "active":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found or access denied.",
        )

    return organization_id


def resolve_workspace(
    db: Session,
    principal: dict,
    workspace_id: str,
) -> str:
    """Verify the principal has access to the requested workspace.

    Args:
        db: Database session
        principal: Authenticated user principal (from authenticate_user)
        workspace_id: Workspace ID to verify access for

    Returns:
        workspace_id if valid

    Raises:
        HTTPException 404 if not accessible
    """
    user_id = principal.get("user_id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    # Workspace belongs to an organization; verify membership of that org
    workspace = db.query(Workspace).filter(Workspace.id == workspace_id).first()
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found.",
        )

    # Now verify user is a member of workspace.organization_id
    member = (
        db.query(OrganizationMember)
        .filter(
            OrganizationMember.user_id == user_id,
            OrganizationMember.organization_id == workspace.organization_id,
        )
        .first()
    )

    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found or access denied.",
        )

    # Suspended members lose access immediately (DR-09)
    if member.status != "active":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found or access denied.",
        )

    return workspace_id
