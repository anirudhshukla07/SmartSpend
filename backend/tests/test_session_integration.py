"""
Integration tests for session management on authenticated endpoints
Tests that session validation and expiry work across all authenticated routes
"""
import pytest
from datetime import datetime, timedelta
from fastapi import HTTPException
from app.models import UserSession, Budget
from app.auth import create_session_token, get_current_user


def test_authenticated_endpoint_validates_session(test_db, test_user):
    """Test that authenticated endpoints validate session tokens"""
    # Create a valid session
    token = create_session_token()
    session = UserSession(
        user_id=test_user.id,
        session_token=token,
        last_activity=datetime.utcnow()
    )
    test_db.add(session)
    test_db.commit()
    
    # Mock authorization header
    authorization = f"Bearer {token}"
    
    # Call get_current_user (used by all authenticated endpoints)
    user = get_current_user(authorization=authorization, db=test_db)
    
    assert user.id == test_user.id


def test_authenticated_endpoint_rejects_expired_session(test_db, test_user):
    """Test that authenticated endpoints reject expired sessions"""
    # Create an expired session (8 days old)
    token = create_session_token()
    expired_activity = datetime.utcnow() - timedelta(days=8)
    session = UserSession(
        user_id=test_user.id,
        session_token=token,
        last_activity=expired_activity
    )
    test_db.add(session)
    test_db.commit()
    
    # Mock authorization header
    authorization = f"Bearer {token}"
    
    # Attempt to access authenticated endpoint (should fail)
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(authorization=authorization, db=test_db)
    
    assert exc_info.value.status_code == 401
    assert "expired" in exc_info.value.detail.lower()


def test_authenticated_endpoint_rejects_invalid_token(test_db):
    """Test that authenticated endpoints reject invalid tokens"""
    # Mock authorization header with invalid token
    authorization = "Bearer invalid-token-xyz"
    
    # Attempt to access authenticated endpoint (should fail)
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(authorization=authorization, db=test_db)
    
    assert exc_info.value.status_code == 401


def test_authenticated_endpoint_rejects_missing_token(test_db):
    """Test that authenticated endpoints reject requests without tokens"""
    # Attempt to access authenticated endpoint without token (should fail)
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(authorization=None, db=test_db)
    
    assert exc_info.value.status_code == 401
    assert "missing" in exc_info.value.detail.lower()


def test_session_activity_updates_on_each_request(test_db, test_user):
    """Test that last_activity updates on each authenticated request"""
    import time
    
    # Create a session
    token = create_session_token()
    initial_activity = datetime.utcnow() - timedelta(hours=2)
    session = UserSession(
        user_id=test_user.id,
        session_token=token,
        last_activity=initial_activity
    )
    test_db.add(session)
    test_db.commit()
    session_id = session.id
    
    # Mock authorization header
    authorization = f"Bearer {token}"
    
    # Make first request
    time.sleep(0.1)
    user = get_current_user(authorization=authorization, db=test_db)
    test_db.refresh(session)
    first_activity = session.last_activity
    
    # Verify activity was updated
    assert first_activity > initial_activity
    assert user.id == test_user.id
    
    # Make second request after a small delay
    time.sleep(0.1)
    user = get_current_user(authorization=authorization, db=test_db)
    test_db.refresh(session)
    second_activity = session.last_activity
    
    # Verify activity was updated again
    assert second_activity > first_activity


def test_multiple_sessions_per_user(test_db, test_user):
    """Test that a user can have multiple active sessions"""
    # Create two sessions for the same user
    token1 = create_session_token()
    token2 = create_session_token()
    
    session1 = UserSession(
        user_id=test_user.id,
        session_token=token1,
        last_activity=datetime.utcnow()
    )
    session2 = UserSession(
        user_id=test_user.id,
        session_token=token2,
        last_activity=datetime.utcnow()
    )
    
    test_db.add(session1)
    test_db.add(session2)
    test_db.commit()
    
    # Both sessions should work
    user1 = get_current_user(authorization=f"Bearer {token1}", db=test_db)
    user2 = get_current_user(authorization=f"Bearer {token2}", db=test_db)
    
    assert user1.id == test_user.id
    assert user2.id == test_user.id


def test_expired_session_is_deleted(test_db, test_user):
    """Test that expired sessions are automatically deleted"""
    # Create an expired session
    token = create_session_token()
    expired_activity = datetime.utcnow() - timedelta(days=10)
    session = UserSession(
        user_id=test_user.id,
        session_token=token,
        last_activity=expired_activity
    )
    test_db.add(session)
    test_db.commit()
    session_id = session.id
    
    # Attempt to use expired session
    authorization = f"Bearer {token}"
    
    with pytest.raises(HTTPException):
        get_current_user(authorization=authorization, db=test_db)
    
    # Verify session was deleted from database
    deleted_session = test_db.query(UserSession).filter(
        UserSession.id == session_id
    ).first()
    
    assert deleted_session is None


def test_session_expiry_boundary_exactly_7_days(test_db, test_user):
    """Test session expiry at exactly 7 days boundary"""
    # Create a session with last_activity exactly 7 days ago
    token = create_session_token()
    boundary_activity = datetime.utcnow() - timedelta(days=7, seconds=1)
    session = UserSession(
        user_id=test_user.id,
        session_token=token,
        last_activity=boundary_activity
    )
    test_db.add(session)
    test_db.commit()
    
    # Mock authorization header
    authorization = f"Bearer {token}"
    
    # Session should be expired (> 7 days)
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(authorization=authorization, db=test_db)
    
    assert exc_info.value.status_code == 401
    assert "expired" in exc_info.value.detail.lower()
