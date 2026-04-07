"""
Tests for authentication logging
Requirements: 13.7
"""
import pytest
from fastapi.testclient import TestClient
from app.models import AuthLog, User
from app.auth import hash_password


def test_successful_signup_logs_auth_attempt(client: TestClient, test_db):
    """Test that successful signup creates an auth log entry"""
    # Clear any existing auth logs
    test_db.query(AuthLog).delete()
    test_db.commit()
    
    # Perform signup
    response = client.post("/auth/signup", json={
        "name": "Test User",
        "email": "newuser@example.com",
        "password": "TestPass123"
    })
    
    assert response.status_code == 200
    
    # Check auth log was created
    auth_log = test_db.query(AuthLog).filter(
        AuthLog.email == "newuser@example.com",
        AuthLog.action == "signup"
    ).first()
    
    assert auth_log is not None
    assert auth_log.success is True
    assert auth_log.user_id is not None
    assert auth_log.failure_reason is None


def test_failed_signup_logs_auth_attempt(client: TestClient, test_db):
    """Test that failed signup (duplicate email) creates an auth log entry"""
    # Create existing user
    existing_user = User(
        name="Existing User",
        email="existing@example.com",
        password_hash=hash_password("TestPass123")
    )
    test_db.add(existing_user)
    test_db.commit()
    
    # Clear any existing auth logs
    test_db.query(AuthLog).delete()
    test_db.commit()
    
    # Attempt signup with duplicate email
    response = client.post("/auth/signup", json={
        "name": "Test User",
        "email": "existing@example.com",
        "password": "TestPass123"
    })
    
    assert response.status_code == 400
    
    # Check auth log was created
    auth_log = test_db.query(AuthLog).filter(
        AuthLog.email == "existing@example.com",
        AuthLog.action == "signup"
    ).first()
    
    assert auth_log is not None
    assert auth_log.success is False
    assert auth_log.failure_reason == "Email already exists"


def test_successful_login_logs_auth_attempt(client: TestClient, test_db, test_user):
    """Test that successful login creates an auth log entry"""
    # Clear any existing auth logs
    test_db.query(AuthLog).delete()
    test_db.commit()
    
    # Perform login
    response = client.post("/auth/login", json={
        "email": test_user.email,
        "password": "TestPass123"
    })
    
    assert response.status_code == 200
    
    # Check auth log was created
    auth_log = test_db.query(AuthLog).filter(
        AuthLog.email == test_user.email,
        AuthLog.action == "login"
    ).first()
    
    assert auth_log is not None
    assert auth_log.success is True
    assert auth_log.user_id == test_user.id
    assert auth_log.failure_reason is None


def test_failed_login_logs_auth_attempt(client: TestClient, test_db, test_user):
    """Test that failed login creates an auth log entry"""
    # Clear any existing auth logs
    test_db.query(AuthLog).delete()
    test_db.commit()
    
    # Attempt login with wrong password
    response = client.post("/auth/login", json={
        "email": test_user.email,
        "password": "WrongPassword"
    })
    
    assert response.status_code == 401
    
    # Check auth log was created
    auth_log = test_db.query(AuthLog).filter(
        AuthLog.email == test_user.email,
        AuthLog.action == "login"
    ).first()
    
    assert auth_log is not None
    assert auth_log.success is False
    assert auth_log.user_id == test_user.id
    assert auth_log.failure_reason == "Invalid credentials"


def test_failed_login_nonexistent_user_logs_auth_attempt(client: TestClient, test_db):
    """Test that failed login for nonexistent user creates an auth log entry"""
    # Clear any existing auth logs
    test_db.query(AuthLog).delete()
    test_db.commit()
    
    # Attempt login with nonexistent email
    response = client.post("/auth/login", json={
        "email": "nonexistent@example.com",
        "password": "SomePassword123"
    })
    
    assert response.status_code == 401
    
    # Check auth log was created
    auth_log = test_db.query(AuthLog).filter(
        AuthLog.email == "nonexistent@example.com",
        AuthLog.action == "login"
    ).first()
    
    assert auth_log is not None
    assert auth_log.success is False
    assert auth_log.user_id is None
    assert auth_log.failure_reason == "Invalid credentials"


def test_logout_logs_auth_attempt(client: TestClient, test_db, test_user):
    """Test that logout creates an auth log entry"""
    # Login first
    login_response = client.post("/auth/login", json={
        "email": test_user.email,
        "password": "TestPass123"
    })
    assert login_response.status_code == 200
    
    # Clear any existing auth logs
    test_db.query(AuthLog).delete()
    test_db.commit()
    
    # Perform logout
    response = client.post("/auth/logout")
    
    assert response.status_code == 200
    
    # Check auth log was created
    auth_log = test_db.query(AuthLog).filter(
        AuthLog.email == test_user.email,
        AuthLog.action == "logout"
    ).first()
    
    assert auth_log is not None
    assert auth_log.success is True
    assert auth_log.user_id == test_user.id


def test_auth_log_captures_ip_address(client: TestClient, test_db, test_user):
    """Test that auth logs capture IP address"""
    # Clear any existing auth logs
    test_db.query(AuthLog).delete()
    test_db.commit()
    
    # Perform login
    response = client.post("/auth/login", json={
        "email": test_user.email,
        "password": "TestPass123"
    })
    
    assert response.status_code == 200
    
    # Check auth log captured IP address
    auth_log = test_db.query(AuthLog).filter(
        AuthLog.email == test_user.email,
        AuthLog.action == "login"
    ).first()
    
    assert auth_log is not None
    assert auth_log.ip_address is not None
    # TestClient uses testclient as the default host
    assert auth_log.ip_address == "testclient"


def test_auth_log_captures_user_agent(client: TestClient, test_db, test_user):
    """Test that auth logs capture user agent"""
    # Clear any existing auth logs
    test_db.query(AuthLog).delete()
    test_db.commit()
    
    # Perform login with custom user agent
    response = client.post(
        "/auth/login",
        json={
            "email": test_user.email,
            "password": "TestPass123"
        },
        headers={"User-Agent": "TestClient/1.0"}
    )
    
    assert response.status_code == 200
    
    # Check auth log captured user agent
    auth_log = test_db.query(AuthLog).filter(
        AuthLog.email == test_user.email,
        AuthLog.action == "login"
    ).first()
    
    assert auth_log is not None
    assert auth_log.user_agent is not None
    assert "TestClient" in auth_log.user_agent


def test_auth_log_timestamp_is_set(client: TestClient, test_db, test_user):
    """Test that auth logs have timestamps"""
    # Clear any existing auth logs
    test_db.query(AuthLog).delete()
    test_db.commit()
    
    # Perform login
    response = client.post("/auth/login", json={
        "email": test_user.email,
        "password": "TestPass123"
    })
    
    assert response.status_code == 200
    
    # Check auth log has timestamp
    auth_log = test_db.query(AuthLog).filter(
        AuthLog.email == test_user.email,
        AuthLog.action == "login"
    ).first()
    
    assert auth_log is not None
    assert auth_log.created_at is not None


def test_multiple_auth_attempts_create_multiple_logs(client: TestClient, test_db, test_user):
    """Test that multiple authentication attempts create separate log entries"""
    # Clear any existing auth logs
    test_db.query(AuthLog).delete()
    test_db.commit()
    
    # Perform multiple login attempts
    for _ in range(3):
        client.post("/auth/login", json={
            "email": test_user.email,
            "password": "WrongPassword"
        })
    
    # Check multiple auth logs were created
    auth_logs = test_db.query(AuthLog).filter(
        AuthLog.email == test_user.email,
        AuthLog.action == "login"
    ).all()
    
    assert len(auth_logs) == 3
    assert all(log.success is False for log in auth_logs)
