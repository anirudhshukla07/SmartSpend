"""
Tests for authentication module
"""
import pytest
from app.auth import hash_password, verify_password, create_session_token


def test_hash_password_creates_bcrypt_hash():
    """Test that hash_password creates a valid bcrypt hash"""
    password = "TestPassword123"
    hashed = hash_password(password)
    
    # Bcrypt hashes start with $2b$ and are 60 characters long
    assert hashed.startswith("$2b$")
    assert len(hashed) == 60


def test_hash_password_uses_cost_factor_12():
    """Test that bcrypt uses cost factor 12"""
    password = "TestPassword123"
    hashed = hash_password(password)
    
    # Cost factor is in the hash: $2b$12$...
    assert hashed.startswith("$2b$12$")


def test_hash_password_generates_unique_hashes():
    """Test that same password generates different hashes (due to salt)"""
    password = "TestPassword123"
    hash1 = hash_password(password)
    hash2 = hash_password(password)
    
    # Hashes should be different due to different salts
    assert hash1 != hash2


def test_verify_password_correct():
    """Test that verify_password returns True for correct password"""
    password = "TestPassword123"
    hashed = hash_password(password)
    
    assert verify_password(password, hashed) is True


def test_verify_password_incorrect():
    """Test that verify_password returns False for incorrect password"""
    password = "TestPassword123"
    wrong_password = "WrongPassword456"
    hashed = hash_password(password)
    
    assert verify_password(wrong_password, hashed) is False


def test_create_session_token_format():
    """Test that session token is a valid UUID"""
    token = create_session_token()
    
    # UUID4 format: 8-4-4-4-12 characters
    parts = token.split("-")
    assert len(parts) == 5
    assert len(parts[0]) == 8
    assert len(parts[1]) == 4
    assert len(parts[2]) == 4
    assert len(parts[3]) == 4
    assert len(parts[4]) == 12


def test_create_session_token_unique():
    """Test that session tokens are unique"""
    token1 = create_session_token()
    token2 = create_session_token()
    
    assert token1 != token2


def test_session_validation_with_valid_token(test_db, test_user):
    """Test that get_current_user works with a valid session token"""
    from app.auth import get_current_user
    from app.models import UserSession
    from datetime import datetime
    
    # Create a session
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
    
    # Get current user
    user = get_current_user(authorization=authorization, db=test_db)
    
    assert user.id == test_user.id
    assert user.email == test_user.email


def test_session_validation_updates_last_activity(test_db, test_user):
    """Test that session validation updates last_activity timestamp"""
    from app.auth import get_current_user
    from app.models import UserSession
    from datetime import datetime, timedelta
    import time
    
    # Create a session with old last_activity
    token = create_session_token()
    old_activity = datetime.utcnow() - timedelta(hours=1)
    session = UserSession(
        user_id=test_user.id,
        session_token=token,
        last_activity=old_activity
    )
    test_db.add(session)
    test_db.commit()
    
    # Mock authorization header
    authorization = f"Bearer {token}"
    
    # Small delay to ensure timestamp difference
    time.sleep(0.1)
    
    # Get current user (should update last_activity)
    user = get_current_user(authorization=authorization, db=test_db)
    
    # Refresh session from database
    test_db.refresh(session)
    
    # Verify last_activity was updated
    assert session.last_activity > old_activity
    assert user.id == test_user.id


def test_session_expiry_after_7_days(test_db, test_user):
    """Test that sessions expire after 7 days of inactivity"""
    from app.auth import get_current_user
    from app.models import UserSession
    from datetime import datetime, timedelta
    from fastapi import HTTPException
    
    # Create a session with last_activity 8 days ago (expired)
    token = create_session_token()
    expired_activity = datetime.utcnow() - timedelta(days=8)
    session = UserSession(
        user_id=test_user.id,
        session_token=token,
        last_activity=expired_activity
    )
    test_db.add(session)
    test_db.commit()
    session_id = session.id
    
    # Mock authorization header
    authorization = f"Bearer {token}"
    
    # Attempt to get current user (should fail with expired session)
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(authorization=authorization, db=test_db)
    
    assert exc_info.value.status_code == 401
    assert "expired" in exc_info.value.detail.lower()
    
    # Verify session was deleted
    deleted_session = test_db.query(UserSession).filter(UserSession.id == session_id).first()
    assert deleted_session is None


def test_session_not_expired_within_7_days(test_db, test_user):
    """Test that sessions are valid within 7 days of activity"""
    from app.auth import get_current_user
    from app.models import UserSession
    from datetime import datetime, timedelta
    
    # Create a session with last_activity 6 days ago (still valid)
    token = create_session_token()
    recent_activity = datetime.utcnow() - timedelta(days=6)
    session = UserSession(
        user_id=test_user.id,
        session_token=token,
        last_activity=recent_activity
    )
    test_db.add(session)
    test_db.commit()
    
    # Mock authorization header
    authorization = f"Bearer {token}"
    
    # Get current user (should succeed)
    user = get_current_user(authorization=authorization, db=test_db)
    
    assert user.id == test_user.id
    assert user.email == test_user.email


def test_session_validation_with_invalid_token(test_db):
    """Test that get_current_user fails with invalid token"""
    from app.auth import get_current_user
    from fastapi import HTTPException
    
    # Mock authorization header with invalid token
    authorization = "Bearer invalid-token-12345"
    
    # Attempt to get current user (should fail)
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(authorization=authorization, db=test_db)
    
    assert exc_info.value.status_code == 401
    assert "invalid" in exc_info.value.detail.lower()


def test_session_validation_without_authorization_header(test_db):
    """Test that get_current_user fails without authorization header"""
    from app.auth import get_current_user
    from fastapi import HTTPException
    
    # Attempt to get current user without authorization
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(authorization=None, db=test_db)
    
    assert exc_info.value.status_code == 401
    assert "missing" in exc_info.value.detail.lower()
