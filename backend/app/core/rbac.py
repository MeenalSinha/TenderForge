"""
Server-side Role-Based Access Control (RBAC) Engine for TenderForge.

Roles:
- Viewer: Read-only access to workspaces, tenders, proposals, audits, and financial schedules.
- Author: Ingest documents, draft proposal sections, add BOQ line items, run AI extractions.
- Reviewer: Audit compliance, execute bid audits, trigger proposal optimizations, harvest risks.
- Approver: Executive sign-off for Bid/No-Bid decisions, proposal sign-offs, and financial locking.
- Admin: All permissions, workspace configuration, user role assignments.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.security_auth import decode_access_token
from backend.app.infrastructure.database.session import get_db

logger = logging.getLogger(__name__)


class Role(str, Enum):
    VIEWER = "Viewer"
    AUTHOR = "Author"
    REVIEWER = "Reviewer"
    APPROVER = "Approver"
    ADMIN = "Admin"


ROLE_HIERARCHY = {
    Role.VIEWER: 1,
    Role.AUTHOR: 2,
    Role.REVIEWER: 3,
    Role.APPROVER: 4,
    Role.ADMIN: 5,
}

ROLE_PERMISSIONS = {
    Role.VIEWER: ["read"],
    Role.AUTHOR: ["read", "write", "draft"],
    Role.REVIEWER: ["read", "write", "draft", "audit", "optimize"],
    Role.APPROVER: ["read", "write", "draft", "audit", "optimize", "approve"],
    Role.ADMIN: ["read", "write", "draft", "audit", "optimize", "approve", "admin"],
}


class Principal:
    """Authenticated user principal with verified identity and memberships."""

    def __init__(
        self,
        user_id: str,
        email: str,
        role: str,
        org_id: str,
        workspace_ids: List[str],
        is_active: bool = True,
    ):
        self.user_id = user_id
        self.email = email
        self.role = role
        self.org_id = org_id
        self.workspace_ids = workspace_ids
        self.is_active = is_active

    def to_dict(self) -> Dict[str, any]:
        """Convert principal to dictionary for backward compatibility."""
        return {
            "user_id": self.user_id,
            "email": self.email,
            "role": self.role,
            "org_id": self.org_id,
            "workspace_ids": self.workspace_ids,
            "is_active": self.is_active,
        }


def verify_role_permission(
    user_role: str,
    required_role: Role,
) -> bool:
    """Check if the user's role meets or exceeds the required hierarchical role level."""
    try:
        user_r = Role(user_role)
    except ValueError:
        user_r = Role.VIEWER

    user_level = ROLE_HIERARCHY.get(user_r, 1)
    req_level = ROLE_HIERARCHY.get(required_role, 1)
    return user_level >= req_level


def get_current_user_claims(
    authorization: Optional[str] = Header(None),
) -> dict:
    """Extract authenticated user claims from Authorization Bearer JWT header.

    The browser or API client must supply a valid signed JWT access token.
    Client-supplied X-User-Role and X-User-Id headers are untrusted and rejected.
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token required. Please sign in.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = authorization.split(" ", 1)[1].strip()
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return {
        "user_id": payload.get("sub"),
        "email": payload.get("email"),
        "role": payload.get("role", "Viewer"),
        "org_id": payload.get("org_id", settings.default_organization_id),
    }


def authenticate_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db),
) -> Principal:
    """Authenticate user via JWT, verify session validity and user status.

    This is the default-deny authentication dependency for all protected routes.

    Validates:
    - JWT signature, expiry, and algorithm
    - Session exists and is not revoked
    - Session has not expired
    - User exists and is active (not suspended)

    Returns:
        Principal object with user identity and workspace memberships

    Raises:
        HTTPException 401 for authentication failures
    """
    # Step 1: Decode and verify JWT
    claims = get_current_user_claims(authorization)
    user_id = claims.get("user_id")

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing user identifier.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Step 2: Load User record and verify active status
    from backend.app.infrastructure.database.models import User, UserSession, Workspace

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        logger.warning(f"Authentication failed: User {user_id} not found")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: user not found.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        logger.warning(f"Authentication failed: User {user_id} is suspended/inactive")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account suspended. Contact your administrator.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Step 3: Verify session validity (token must correspond to an active session)
    # Extract the actual token for hash lookup
    token = authorization.split(" ", 1)[1].strip()
    from backend.app.core.security_auth import hash_token
    token_hash = hash_token(token)

    now = datetime.now(timezone.utc)
    session = (
        db.query(UserSession)
        .filter(
            UserSession.user_id == user_id,
            UserSession.token_hash == token_hash,
            UserSession.is_revoked == False,  # noqa: E712
            UserSession.expires_at > now,
        )
        .first()
    )

    if not session:
        logger.warning(f"Authentication failed: No valid session for user {user_id}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Step 4: Resolve workspace memberships via organization membership
    from backend.app.infrastructure.database.models import OrganizationMember

    org_id = claims.get("org_id", settings.default_organization_id)

    # Verify user is a member of the claimed organization
    membership = (
        db.query(OrganizationMember)
        .filter(
            OrganizationMember.user_id == user_id,
            OrganizationMember.organization_id == org_id,
        )
        .first()
    )

    if not membership:
        logger.warning(
            f"Authentication failed: User {user_id} not a member of org {org_id}"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid organization membership.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Suspended members lose access immediately — membership row exists but status ≠ active
    if getattr(membership, "status", "active") != "active":
        logger.warning(
            f"Authentication failed: User {user_id} membership in org {org_id} is suspended"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Organisation membership is suspended. Contact your administrator.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Resolve active non-revoked, non-expired RoleDelegation (Phase 17)
    from backend.app.infrastructure.database.models import RoleDelegation

    now_naive = now.replace(tzinfo=None)
    effective_role = membership.role
    try:
        effective_level = ROLE_HIERARCHY.get(Role(effective_role), 1)
    except ValueError:
        effective_level = 1

    active_delegations = (
        db.query(RoleDelegation)
        .filter(
            RoleDelegation.organization_id == org_id,
            RoleDelegation.delegate_user_id == user_id,
            RoleDelegation.revoked_at.is_(None),
            RoleDelegation.starts_at <= now_naive,
            RoleDelegation.expires_at > now_naive,
        )
        .all()
    )
    for deleg in active_delegations:
        try:
            deleg_role_enum = Role(deleg.delegated_role)
            deleg_level = ROLE_HIERARCHY.get(deleg_role_enum, 1)
            if deleg_level > effective_level:
                effective_role = deleg_role_enum.value
                effective_level = deleg_level
        except ValueError:
            continue

    # Resolve workspace IDs for this organization
    workspace_ids = [
        ws.id
        for ws in db.query(Workspace)
        .filter(Workspace.organization_id == org_id)
        .all()
    ]

    logger.info(
        f"Authenticated user {user_id} ({user.email}) for org {org_id} "
        f"with {len(workspace_ids)} workspaces"
    )

    return Principal(
        user_id=user.id,
        email=user.email,
        role=effective_role,  # Use role from org membership + active delegations, not JWT claim
        org_id=org_id,
        workspace_ids=workspace_ids,
        is_active=user.is_active,
    )


def require_role(required_role: Role):
    """FastAPI dependency to enforce minimum role authorization via verified JWT Bearer token.

    This dependency should be used in addition to authenticate_user for endpoints
    that require specific role levels.
    """
    def dependency(
        principal: Principal = Depends(authenticate_user),
    ) -> str:
        role_str = principal.role

        if not verify_role_permission(role_str, required_role):
            logger.warning(
                "Access denied: User '%s' with role '%s' requires '%s'",
                principal.user_id,
                role_str,
                required_role.value,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: Action requires at least '{required_role.value}' role.",
            )
        return role_str

    return dependency
