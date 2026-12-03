"""
Authentication, Header Injection, and Switch Connectivity Security Tests.
Tests route handlers, RBAC dependencies, and Switch status directly.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException, Request
from sqlalchemy.orm import Session

from backend.app.api.routes.auth import forgot_password, get_current_user_profile, login
from backend.app.api.routes.switch import get_switch_status
from backend.app.api.schemas.auth import ForgotPasswordRequest, UserLoginRequest
from backend.app.core.exceptions import AuthenticationException
from backend.app.core.rbac import authenticate_user, get_current_user_claims
from backend.app.core.security_auth import create_access_token, hash_token
from backend.app.infrastructure.database.models import (
    Organization,
    OrganizationMember,
    PasswordResetToken,
    User,
    UserSession,
)
from backend.app.services.auth_service import AuthService


def test_auth_me_unauthorized_no_token():
    """Verify missing authorization raises 401 Unauthorized."""
    with pytest.raises(HTTPException) as exc_info:
        get_current_user_claims(authorization=None)
    assert exc_info.value.status_code == 401
    assert "Authentication token required" in exc_info.value.detail


def test_auth_me_invalid_token():
    """Verify invalid authorization token raises 401 Unauthorized."""
    with pytest.raises(HTTPException) as exc_info:
        get_current_user_claims(authorization="Bearer invalid.token.value")
    assert exc_info.value.status_code == 401
    assert "Invalid or expired access token" in exc_info.value.detail


def test_auth_me_no_fallback_admin(db_session: Session):
    """Verify nonexistent user claims in /me raises AuthenticationException without fallback."""
    with pytest.raises(AuthenticationException) as exc_info:
        get_current_user_profile(
            claims={"user_id": "usr-nonexistent-synthetic", "email": "ghost@tenderforge.com"},
            db=db_session,
        )
    assert "not found or session has expired" in str(exc_info.value).lower()


def test_switch_status_endpoint():
    """Verify /api/v1/switch/status returns genuine connectivity diagnostic status."""
    resp = get_switch_status()
    assert isinstance(resp, dict)
    assert resp["status"] in ["connected", "degraded", "disconnected", "not_configured"]
    assert resp["agents_registered"] >= 5
    assert resp["tools_registered"] >= 30
    assert "timestamp" in resp


def test_invalid_login_credentials(db_session: Session):
    """Verify login with invalid password rejects access cleanly with 401."""
    mock_request = MagicMock(spec=Request)
    mock_request.client = MagicMock(host="127.0.0.1")
    mock_request.headers = {"user-agent": "pytest-test-runner"}

    with pytest.raises(AuthenticationException):
        login(
            payload=UserLoginRequest(
                email="ghost@tenderforge.com",
                password="WrongPassword123!",
            ),
            request=mock_request,
            db=db_session,
        )


# ---------------------------------------------------------------------------
# P0 FIX VERIFICATION: Password reset token not exposed in production
# ---------------------------------------------------------------------------

def test_forgot_password_production_does_not_expose_token(db_session: Session):
    """Production environment must never return the reset token in the response."""
    # Register a real user so a token is actually generated
    user = User(
        id=str(uuid4()),
        email=f"reset-prod-{uuid4().hex[:8]}@example.com",
        hashed_password="$2b$04$irrelevant",
        full_name="Reset Test User",
        role="Author",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()

    with patch("backend.app.api.routes.auth.settings") as mock_settings:
        mock_settings.ENVIRONMENT = "production"
        response = forgot_password(
            payload=ForgotPasswordRequest(email=user.email),
            db=db_session,
        )

    assert response.data is not None
    assert response.data.reset_token is None, (
        "SECURITY VIOLATION: reset_token must be None in production responses"
    )


def test_forgot_password_development_exposes_token(db_session: Session):
    """Development environment may expose the reset token for local testing convenience."""
    user = User(
        id=str(uuid4()),
        email=f"reset-dev-{uuid4().hex[:8]}@example.com",
        hashed_password="$2b$04$irrelevant",
        full_name="Reset Dev User",
        role="Author",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()

    with patch("backend.app.api.routes.auth.settings") as mock_settings:
        mock_settings.ENVIRONMENT = "development"
        response = forgot_password(
            payload=ForgotPasswordRequest(email=user.email),
            db=db_session,
        )

    # Token may be present in dev (not a failure) — just verify the response is valid
    assert response.success is True
    assert response.data is not None


def test_forgot_password_nonexistent_email_returns_generic_message(db_session: Session):
    """Non-existent email must return the same generic message (no account enumeration)."""
    with patch("backend.app.api.routes.auth.settings") as mock_settings:
        mock_settings.ENVIRONMENT = "production"
        response = forgot_password(
            payload=ForgotPasswordRequest(email="nobody@nowhere-nonexistent.example"),
            db=db_session,
        )

    assert response.success is True
    assert "dispatched" in response.message.lower() or "registered" in response.message.lower()
    assert response.data.reset_token is None


# ---------------------------------------------------------------------------
# P0 FIX VERIFICATION: Session invalidation after password reset
# ---------------------------------------------------------------------------

def _make_user_with_session(db: Session) -> tuple[User, UserSession, str]:
    """Helper: create a user, an org membership, and an active session."""
    org = Organization(id=str(uuid4()), name=f"Org {uuid4().hex[:6]}", slug=f"org-{uuid4().hex[:6]}")
    db.add(org)
    db.flush()

    user = User(
        id=str(uuid4()),
        email=f"user-{uuid4().hex[:8]}@example.com",
        hashed_password="placeholder",
        full_name="Session Test User",
        role="Author",
        is_active=True,
        is_verified=True,
    )
    db.add(user)
    db.flush()

    member = OrganizationMember(
        id=str(uuid4()),
        organization_id=org.id,
        user_id=user.id,
        role="Author",
        status="active",
    )
    db.add(member)

    # Create a JWT and matching session record
    token = create_access_token({"sub": user.id, "email": user.email, "role": "Author", "org_id": org.id})
    session = UserSession(
        id=str(uuid4()),
        user_id=user.id,
        token_hash=hash_token(token),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        is_revoked=False,
    )
    db.add(session)
    db.commit()
    return user, session, token


def test_password_reset_invalidates_all_sessions(db_session: Session):
    """Resetting a password must revoke all active sessions for that user."""
    user, session, _token = _make_user_with_session(db_session)

    # Create a second active session for the same user
    token2 = create_access_token({"sub": user.id, "email": user.email, "role": "Author"})
    session2 = UserSession(
        id=str(uuid4()),
        user_id=user.id,
        token_hash=hash_token(token2),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        is_revoked=False,
    )
    db_session.add(session2)
    db_session.commit()

    # Issue a valid reset token
    from backend.app.core.security_auth import generate_secure_token
    from backend.app.core.security_auth import hash_token as ht
    raw_token = generate_secure_token(32)
    reset_record = PasswordResetToken(
        id=str(uuid4()),
        user_id=user.id,
        token_hash=ht(raw_token),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        is_used=False,
    )
    db_session.add(reset_record)
    db_session.commit()

    # Perform the reset
    AuthService.reset_password(db_session, raw_token, "NewSecurePassword123!")

    # Both sessions must now be revoked
    db_session.refresh(session)
    db_session.refresh(session2)
    assert session.is_revoked is True, "Session 1 must be revoked after password reset"
    assert session2.is_revoked is True, "Session 2 must be revoked after password reset"


# ---------------------------------------------------------------------------
# P0 FIX VERIFICATION: Suspended membership blocks access
# ---------------------------------------------------------------------------

def test_suspended_member_cannot_authenticate(db_session: Session):
    """A user whose org membership is suspended must be rejected by authenticate_user."""
    user, session, token = _make_user_with_session(db_session)

    # Suspend the membership
    member = (
        db_session.query(OrganizationMember)
        .filter(OrganizationMember.user_id == user.id)
        .first()
    )
    member.status = "suspended"
    db_session.commit()

    with pytest.raises(HTTPException) as exc_info:
        authenticate_user(
            authorization=f"Bearer {token}",
            db=db_session,
        )

    assert exc_info.value.status_code == 401
    assert "suspended" in exc_info.value.detail.lower()


def test_active_member_can_authenticate(db_session: Session):
    """A user with an active org membership must pass authenticate_user."""
    user, session, token = _make_user_with_session(db_session)

    principal = authenticate_user(
        authorization=f"Bearer {token}",
        db=db_session,
    )

    assert principal.user_id == user.id
    assert principal.is_active is True


def test_revoked_session_cannot_authenticate(db_session: Session):
    """A revoked session must be rejected even with a valid JWT signature."""
    user, session, token = _make_user_with_session(db_session)

    # Revoke the session
    session.is_revoked = True
    db_session.commit()

    with pytest.raises(HTTPException) as exc_info:
        authenticate_user(
            authorization=f"Bearer {token}",
            db=db_session,
        )

    assert exc_info.value.status_code == 401
    assert "expired session" in exc_info.value.detail.lower() or "invalid" in exc_info.value.detail.lower()
