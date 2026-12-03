"""
Unit tests for Invitation Service — Phase 3 Enterprise Identity & Security.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.infrastructure.database.models import Invitation, Organization, User
from backend.app.services.invitation_service import InvitationService


def test_create_invitation_success(db_session: Session):
    """Create a valid invitation returns invitation + plaintext token."""
    # Create organization and inviter
    org = Organization(id=str(uuid4()), name="Test Org", slug="test-org")
    db_session.add(org)
    db_session.flush()

    inviter = User(
        id=str(uuid4()),
        email="admin@testorg.com",
        hashed_password="hash",
        full_name="Admin User",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    db_session.add(inviter)
    db_session.commit()

    service = InvitationService(db_session)

    invitation, token = service.create_invitation(
        organization_id=org.id,
        email="newuser@example.com",
        role="Author",
        invited_by_user_id=inviter.id,
        expires_in_hours=48,
    )

    assert invitation.id is not None
    assert invitation.organization_id == org.id
    assert invitation.email == "newuser@example.com"
    assert invitation.role == "Author"
    assert invitation.invited_by == inviter.id
    assert invitation.accepted_at is None
    assert invitation.revoked_at is None
    assert len(token) > 20  # Token should be reasonably long
    assert invitation.token_digest != token  # Digest stored, not plaintext


def test_create_invitation_duplicate_active(db_session: Session):
    """Creating duplicate invitation for same email+org raises 400."""
    org = Organization(id=str(uuid4()), name="Test Org", slug="test-org")
    db_session.add(org)
    db_session.flush()

    inviter = User(
        id=str(uuid4()),
        email="admin@testorg.com",
        hashed_password="hash",
        full_name="Admin User",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    db_session.add(inviter)
    db_session.commit()

    service = InvitationService(db_session)

    # Create first invitation
    service.create_invitation(
        organization_id=org.id,
        email="newuser@example.com",
        role="Author",
        invited_by_user_id=inviter.id,
        expires_in_hours=48,
    )

    # Attempt to create duplicate
    with pytest.raises(HTTPException) as exc_info:
        service.create_invitation(
            organization_id=org.id,
            email="newuser@example.com",
            role="Viewer",
            invited_by_user_id=inviter.id,
            expires_in_hours=24,
        )

    assert exc_info.value.status_code == 400
    assert "already exists" in exc_info.value.detail.lower()


def test_accept_invitation_success(db_session: Session):
    """Accepting a valid invitation marks it as accepted."""
    org = Organization(id=str(uuid4()), name="Test Org", slug="test-org")
    db_session.add(org)
    db_session.flush()

    inviter = User(
        id=str(uuid4()),
        email="admin@testorg.com",
        hashed_password="hash",
        full_name="Admin User",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    invitee = User(
        id=str(uuid4()),
        email="newuser@example.com",
        hashed_password="hash",
        full_name="New User",
        role="Viewer",
        is_active=True,
        is_verified=True,
    )
    db_session.add_all([inviter, invitee])
    db_session.commit()

    service = InvitationService(db_session)

    # Create invitation
    invitation, token = service.create_invitation(
        organization_id=org.id,
        email="newuser@example.com",
        role="Author",
        invited_by_user_id=inviter.id,
    )

    # Accept invitation
    accepted = service.accept_invitation(token, invitee.id)

    assert accepted.id == invitation.id
    assert accepted.accepted_at is not None
    assert isinstance(accepted.accepted_at, datetime)
    assert accepted.revoked_at is None


def test_accept_invitation_invalid_token(db_session: Session):
    """Accepting with invalid token raises 404."""
    org = Organization(id=str(uuid4()), name="Test Org", slug="test-org")
    db_session.add(org)
    db_session.flush()

    user = User(
        id=str(uuid4()),
        email="user@example.com",
        hashed_password="hash",
        full_name="User",
        role="Viewer",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()

    service = InvitationService(db_session)

    with pytest.raises(HTTPException) as exc_info:
        service.accept_invitation("fake_token_12345", user.id)

    assert exc_info.value.status_code == 404


def test_accept_invitation_already_accepted(db_session: Session):
    """Accepting an already-accepted invitation raises 400."""
    org = Organization(id=str(uuid4()), name="Test Org", slug="test-org")
    db_session.add(org)
    db_session.flush()

    inviter = User(
        id=str(uuid4()),
        email="admin@testorg.com",
        hashed_password="hash",
        full_name="Admin User",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    invitee = User(
        id=str(uuid4()),
        email="newuser@example.com",
        hashed_password="hash",
        full_name="New User",
        role="Viewer",
        is_active=True,
        is_verified=True,
    )
    db_session.add_all([inviter, invitee])
    db_session.commit()

    service = InvitationService(db_session)

    invitation, token = service.create_invitation(
        organization_id=org.id,
        email="newuser@example.com",
        role="Author",
        invited_by_user_id=inviter.id,
    )

    # Accept once
    service.accept_invitation(token, invitee.id)

    # Try to accept again
    with pytest.raises(HTTPException) as exc_info:
        service.accept_invitation(token, invitee.id)

    assert exc_info.value.status_code == 400
    assert "already been accepted" in exc_info.value.detail.lower()


def test_accept_invitation_expired(db_session: Session):
    """Accepting an expired invitation raises 400."""
    org = Organization(id=str(uuid4()), name="Test Org", slug="test-org")
    db_session.add(org)
    db_session.flush()

    inviter = User(
        id=str(uuid4()),
        email="admin@testorg.com",
        hashed_password="hash",
        full_name="Admin User",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    invitee = User(
        id=str(uuid4()),
        email="newuser@example.com",
        hashed_password="hash",
        full_name="New User",
        role="Viewer",
        is_active=True,
        is_verified=True,
    )
    db_session.add_all([inviter, invitee])
    db_session.commit()

    service = InvitationService(db_session)

    # Create invitation with very short expiry
    invitation, token = service.create_invitation(
        organization_id=org.id,
        email="newuser@example.com",
        role="Author",
        invited_by_user_id=inviter.id,
        expires_in_hours=1,
    )

    # Manually expire it
    invitation.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db_session.commit()

    # Try to accept expired invitation
    with pytest.raises(HTTPException) as exc_info:
        service.accept_invitation(token, invitee.id)

    assert exc_info.value.status_code == 400
    assert "expired" in exc_info.value.detail.lower()


def test_accept_invitation_email_mismatch(db_session: Session):
    """Accepting with wrong user email raises 400."""
    org = Organization(id=str(uuid4()), name="Test Org", slug="test-org")
    db_session.add(org)
    db_session.flush()

    inviter = User(
        id=str(uuid4()),
        email="admin@testorg.com",
        hashed_password="hash",
        full_name="Admin User",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    wrong_user = User(
        id=str(uuid4()),
        email="wronguser@example.com",
        hashed_password="hash",
        full_name="Wrong User",
        role="Viewer",
        is_active=True,
        is_verified=True,
    )
    db_session.add_all([inviter, wrong_user])
    db_session.commit()

    service = InvitationService(db_session)

    # Create invitation for different email
    invitation, token = service.create_invitation(
        organization_id=org.id,
        email="correctuser@example.com",
        role="Author",
        invited_by_user_id=inviter.id,
    )

    # Try to accept with wrong user
    with pytest.raises(HTTPException) as exc_info:
        service.accept_invitation(token, wrong_user.id)

    assert exc_info.value.status_code == 400
    assert "mismatch" in exc_info.value.detail.lower()


def test_revoke_invitation_success(db_session: Session):
    """Revoking an active invitation marks it as revoked."""
    org = Organization(id=str(uuid4()), name="Test Org", slug="test-org")
    db_session.add(org)
    db_session.flush()

    inviter = User(
        id=str(uuid4()),
        email="admin@testorg.com",
        hashed_password="hash",
        full_name="Admin User",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    db_session.add(inviter)
    db_session.commit()

    service = InvitationService(db_session)

    invitation, _token = service.create_invitation(
        organization_id=org.id,
        email="newuser@example.com",
        role="Author",
        invited_by_user_id=inviter.id,
    )

    # Revoke
    revoked = service.revoke_invitation(invitation.id)

    assert revoked.id == invitation.id
    assert revoked.revoked_at is not None
    assert isinstance(revoked.revoked_at, datetime)


def test_revoke_invitation_already_accepted(db_session: Session):
    """Cannot revoke an accepted invitation."""
    org = Organization(id=str(uuid4()), name="Test Org", slug="test-org")
    db_session.add(org)
    db_session.flush()

    inviter = User(
        id=str(uuid4()),
        email="admin@testorg.com",
        hashed_password="hash",
        full_name="Admin User",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    invitee = User(
        id=str(uuid4()),
        email="newuser@example.com",
        hashed_password="hash",
        full_name="New User",
        role="Viewer",
        is_active=True,
        is_verified=True,
    )
    db_session.add_all([inviter, invitee])
    db_session.commit()

    service = InvitationService(db_session)

    invitation, token = service.create_invitation(
        organization_id=org.id,
        email="newuser@example.com",
        role="Author",
        invited_by_user_id=inviter.id,
    )

    # Accept
    service.accept_invitation(token, invitee.id)

    # Try to revoke
    with pytest.raises(HTTPException) as exc_info:
        service.revoke_invitation(invitation.id)

    assert exc_info.value.status_code == 400
    assert "cannot revoke" in exc_info.value.detail.lower()


def test_list_invitations_filters(db_session: Session):
    """List invitations respects filter parameters."""
    org = Organization(id=str(uuid4()), name="Test Org", slug="test-org")
    db_session.add(org)
    db_session.flush()

    inviter = User(
        id=str(uuid4()),
        email="admin@testorg.com",
        hashed_password="hash",
        full_name="Admin User",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    invitee = User(
        id=str(uuid4()),
        email="user1@example.com",
        hashed_password="hash",
        full_name="User 1",
        role="Viewer",
        is_active=True,
        is_verified=True,
    )
    db_session.add_all([inviter, invitee])
    db_session.commit()

    service = InvitationService(db_session)

    # Create 3 invitations
    inv1, token1 = service.create_invitation(
        organization_id=org.id,
        email="user1@example.com",
        role="Author",
        invited_by_user_id=inviter.id,
    )
    inv2, _token2 = service.create_invitation(
        organization_id=org.id,
        email="user2@example.com",
        role="Reviewer",
        invited_by_user_id=inviter.id,
    )
    inv3, _token3 = service.create_invitation(
        organization_id=org.id,
        email="user3@example.com",
        role="Viewer",
        invited_by_user_id=inviter.id,
    )

    # Accept one
    service.accept_invitation(token1, invitee.id)

    # Revoke one
    service.revoke_invitation(inv3.id)

    # List active only (default)
    active_invitations = service.list_invitations(org.id)
    assert len(active_invitations) == 1
    assert active_invitations[0].email == "user2@example.com"

    # List including accepted
    with_accepted = service.list_invitations(
        org.id, include_accepted=True, include_revoked=False
    )
    assert len(with_accepted) == 2

    # List including revoked
    with_revoked = service.list_invitations(
        org.id, include_accepted=False, include_revoked=True
    )
    assert len(with_revoked) == 2

    # List all
    all_invitations = service.list_invitations(
        org.id, include_accepted=True, include_revoked=True
    )
    assert len(all_invitations) == 3
