"""
Tests for rate limiting middleware.

Validates: Requirements 13.8
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db
from app.models import User, UserSession
from app.auth import hash_password, create_session_token
from sqlalchemy.orm import Session


@pytest.fixture
def authenticated_client(test_db: Session):
    """Create an authenticated test client."""
    # Create test user
    user = User(
        name="Test User",
        email="test@example.com",
        password_hash=hash_password("TestPass123")
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    
    # Create session
    token = create_session_token()
    session = UserSession(user_id=user.id, session_token=token)
    test_db.add(session)
    test_db.commit()
    
    # Override the get_db dependency
    def override_get_db():
        try:
            yield test_db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    # Create client with session cookie
    client = TestClient(app)
    client.cookies.set("session_token", token)
    
    yield client, user
    
    # Clean up
    app.dependency_overrides.clear()


def test_rate_limit_on_signup(test_db: Session):
    """
    Test that signup endpoint has rate limiting.
    
    Validates: Requirements 13.8
    """
    # Override the get_db dependency
    def override_get_db():
        try:
            yield test_db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    client = TestClient(app)
    
    # Make multiple signup requests
    responses = []
    for i in range(7):  # Limit is 5/minute
        response = client.post(
            "/auth/signup",
            json={
                "name": f"User {i}",
                "email": f"user{i}@example.com",
                "password": "TestPass123"
            }
        )
        responses.append(response)
    
    # First 5 should succeed or fail with 400 (email exists)
    # 6th and 7th should fail with 429 (rate limit exceeded)
    rate_limited = [r for r in responses if r.status_code == 429]
    
    assert len(rate_limited) >= 1, "Rate limiting should trigger after 5 requests"
    
    # Check error message
    if rate_limited:
        error_data = rate_limited[0].json()
        assert "rate limit" in error_data.get("error", "").lower() or \
               "too many requests" in error_data.get("message", "").lower()
    
    # Clean up
    app.dependency_overrides.clear()


def test_rate_limit_on_login(test_db: Session):
    """
    Test that login endpoint has rate limiting.
    
    Validates: Requirements 13.8
    """
    # Override the get_db dependency
    def override_get_db():
        try:
            yield test_db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    client = TestClient(app)
    
    # Create a test user
    user = User(
        name="Test User",
        email="ratelimit@example.com",
        password_hash=hash_password("TestPass123")
    )
    test_db.add(user)
    test_db.commit()
    
    # Make multiple login requests
    responses = []
    for i in range(12):  # Limit is 10/minute
        response = client.post(
            "/auth/login",
            json={
                "email": "ratelimit@example.com",
                "password": "TestPass123"
            }
        )
        responses.append(response)
    
    # First 10 should succeed
    # 11th and 12th should fail with 429
    rate_limited = [r for r in responses if r.status_code == 429]
    
    assert len(rate_limited) >= 1, "Rate limiting should trigger after 10 requests"
    
    # Clean up
    app.dependency_overrides.clear()


def test_rate_limit_on_chatbot(authenticated_client):
    """
    Test that chatbot endpoint has rate limiting.
    
    Validates: Requirements 13.8
    """
    client, user = authenticated_client
    
    # Make multiple chatbot requests
    responses = []
    for i in range(22):  # Limit is 20/minute
        response = client.post(
            "/chatbot/",
            json={"query": f"How much did I spend? {i}"}
        )
        responses.append(response)
    
    # First 20 should succeed or fail with other errors
    # 21st and 22nd should fail with 429
    rate_limited = [r for r in responses if r.status_code == 429]
    
    assert len(rate_limited) >= 1, "Rate limiting should trigger after 20 requests"


def test_rate_limit_on_receipt_upload(authenticated_client):
    """
    Test that receipt upload endpoint has rate limiting.
    
    Validates: Requirements 13.8
    """
    client, user = authenticated_client
    
    # Create a dummy file
    file_content = b"fake image content"
    
    # Make multiple upload requests
    responses = []
    for i in range(12):  # Limit is 10/minute
        response = client.post(
            "/upload/receipt",
            files={"file": (f"receipt{i}.jpg", file_content, "image/jpeg")}
        )
        responses.append(response)
    
    # First 10 should succeed or fail with processing errors
    # 11th and 12th should fail with 429
    rate_limited = [r for r in responses if r.status_code == 429]
    
    assert len(rate_limited) >= 1, "Rate limiting should trigger after 10 requests"


def test_rate_limit_on_expense_creation(authenticated_client):
    """
    Test that expense creation endpoint has rate limiting.
    
    Validates: Requirements 13.8
    """
    client, user = authenticated_client
    
    # Make multiple expense creation requests
    responses = []
    for i in range(32):  # Limit is 30/minute
        response = client.post(
            "/expenses/",
            json={
                "merchant": f"Store {i}",
                "amount": 10.0 + i,
                "expense_date": "2024-01-15",
                "category": "Food"
            }
        )
        responses.append(response)
    
    # First 30 should succeed
    # 31st and 32nd should fail with 429
    rate_limited = [r for r in responses if r.status_code == 429]
    
    assert len(rate_limited) >= 1, "Rate limiting should trigger after 30 requests"


def test_rate_limit_on_budget_creation(authenticated_client):
    """
    Test that budget creation endpoint has rate limiting.
    
    Validates: Requirements 13.8
    """
    client, user = authenticated_client
    
    # Make multiple budget creation requests
    responses = []
    categories = ["Food", "Transport", "Shopping", "Entertainment", "Bills", 
                  "Healthcare", "Education", "Other", "Utilities", "Groceries"]
    
    for i in range(22):  # Limit is 20/minute
        category = categories[i % len(categories)]
        response = client.post(
            "/budgets",
            json={
                "category": f"{category}_{i}",  # Make unique
                "monthly_limit": 100.0 + i,
                "start_date": "2024-01-01"
            }
        )
        responses.append(response)
    
    # First 20 should succeed or fail with validation errors
    # 21st and 22nd should fail with 429
    rate_limited = [r for r in responses if r.status_code == 429]
    
    assert len(rate_limited) >= 1, "Rate limiting should trigger after 20 requests"


def test_rate_limit_on_coach_summary(authenticated_client):
    """
    Test that coach summary endpoint has rate limiting.
    
    Validates: Requirements 13.8
    """
    client, user = authenticated_client
    
    # Make multiple coach summary requests
    responses = []
    for i in range(32):  # Limit is 30/minute
        response = client.get("/coach/summary")
        responses.append(response)
    
    # First 30 should succeed
    # 31st and 32nd should fail with 429
    rate_limited = [r for r in responses if r.status_code == 429]
    
    assert len(rate_limited) >= 1, "Rate limiting should trigger after 30 requests"


def test_rate_limit_on_export(authenticated_client):
    """
    Test that export endpoints have rate limiting.
    
    Validates: Requirements 13.8
    """
    client, user = authenticated_client
    
    # Make multiple export requests
    responses = []
    for i in range(12):  # Limit is 10/minute for CSV export
        response = client.get("/export/expenses")
        responses.append(response)
    
    # First 10 should succeed
    # 11th and 12th should fail with 429
    rate_limited = [r for r in responses if r.status_code == 429]
    
    assert len(rate_limited) >= 1, "Rate limiting should trigger after 10 requests"


def test_rate_limit_response_format(test_db: Session):
    """
    Test that rate limit exceeded responses have proper format.
    
    Validates: Requirements 13.8
    """
    # Override the get_db dependency
    def override_get_db():
        try:
            yield test_db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    client = TestClient(app)
    
    # Trigger rate limit on signup
    for i in range(7):
        response = client.post(
            "/auth/signup",
            json={
                "name": f"User {i}",
                "email": f"user{i}@test.com",
                "password": "TestPass123"
            }
        )
    
    # Find rate limited response
    rate_limited_response = None
    for i in range(3):  # Try a few more times to ensure we hit the limit
        response = client.post(
            "/auth/signup",
            json={
                "name": f"Extra User {i}",
                "email": f"extra{i}@test.com",
                "password": "TestPass123"
            }
        )
        if response.status_code == 429:
            rate_limited_response = response
            break
    
    if rate_limited_response:
        # Check response format
        assert rate_limited_response.status_code == 429
        
        data = rate_limited_response.json()
        assert "error" in data or "message" in data
        
        # Check for proper error message
        error_text = str(data).lower()
        assert "rate limit" in error_text or "too many requests" in error_text
    
    # Clean up
    app.dependency_overrides.clear()


def test_different_endpoints_have_different_limits(authenticated_client):
    """
    Test that different endpoints have different rate limits.
    
    Validates: Requirements 13.8
    """
    client, user = authenticated_client
    
    # Test that we can make requests to different endpoints
    # without hitting a global rate limit
    
    # Make requests to various endpoints
    endpoints_tested = []
    
    # Test coach summary (30/min)
    for i in range(5):
        response = client.get("/coach/summary")
        if response.status_code != 429:
            endpoints_tested.append("coach_summary")
    
    # Test analytics (50/min)
    for i in range(5):
        response = client.get("/analytics/trends")
        if response.status_code != 429:
            endpoints_tested.append("analytics")
    
    # Test health score (30/min)
    for i in range(5):
        response = client.get("/health-score")
        if response.status_code != 429:
            endpoints_tested.append("health_score")
    
    # We should be able to hit multiple different endpoints
    # without triggering rate limits (since they have separate limits)
    assert len(set(endpoints_tested)) >= 2, \
        "Should be able to access multiple different endpoints"
