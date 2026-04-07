"""
Integration tests for Coach Summary Endpoint

Tests complete data flow and response time.
Requirements: 9.6, 9.7
"""

import pytest
import time
from datetime import date, timedelta
from decimal import Decimal
from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db
from app.models import User, Expense, Budget, Anomaly, UserSession
from app.auth import hash_password, create_session_token


@pytest.fixture
def authenticated_client(test_db):
    """Create an authenticated test client with sample data."""
    # Create test user
    user = User(
        name="Test User",
        email="coach_test@example.com",
        password_hash=hash_password("password123")
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    
    # Create session
    token = create_session_token()
    session = UserSession(user_id=user.id, session_token=token)
    test_db.add(session)
    test_db.commit()
    
    # Create sample data
    today = date.today()
    first_day = date(today.year, today.month, 1)
    
    # Create expenses
    for i in range(15):
        expense = Expense(
            user_id=user.id,
            merchant=f"Merchant {i}",
            amount=Decimal("50.00"),
            expense_date=first_day + timedelta(days=i),
            category="Food" if i % 2 == 0 else "Transport"
        )
        test_db.add(expense)
    
    # Create budgets
    budgets = [
        Budget(
            user_id=user.id,
            category="Food",
            monthly_limit=Decimal("500.00"),
            used_amount=Decimal("400.00"),
            start_date=first_day
        ),
        Budget(
            user_id=user.id,
            category="Transport",
            monthly_limit=Decimal("200.00"),
            used_amount=Decimal("150.00"),
            start_date=first_day
        )
    ]
    for budget in budgets:
        test_db.add(budget)
    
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


class TestCoachSummaryEndpoint:
    """Test suite for /coach/summary endpoint"""
    
    def test_coach_summary_requires_authentication(self, test_db):
        """Test that coach summary endpoint requires authentication
        
        Requirements: 9.5
        """
        def override_get_db():
            try:
                yield test_db
            finally:
                pass
        
        app.dependency_overrides[get_db] = override_get_db
        client = TestClient(app)
        
        response = client.get("/coach/summary")
        assert response.status_code == 401
        
        app.dependency_overrides.clear()
    
    def test_coach_summary_complete_data_flow(self, authenticated_client):
        """Test complete data flow through coach summary endpoint
        
        Requirements: 9.6
        """
        client, user = authenticated_client
        response = client.get("/coach/summary")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify all required fields are present
        assert "monthly_total" in data
        assert "weekly_total" in data
        assert "daily_average" in data
        assert "top_categories" in data
        assert "budget_status" in data
        assert "anomaly_count" in data
        assert "health_score" in data
        assert "predictions" in data
        assert "recent_insights" in data
        assert "spending_trends" in data
    
    def test_coach_summary_response_structure(self, authenticated_client):
        """Test response structure and data types
        
        Requirements: 9.2
        """
        client, user = authenticated_client
        response = client.get("/coach/summary")
        data = response.json()
        
        # Verify data types
        assert isinstance(data["monthly_total"], (int, float))
        assert isinstance(data["weekly_total"], (int, float))
        assert isinstance(data["daily_average"], (int, float))
        assert isinstance(data["top_categories"], list)
        assert isinstance(data["budget_status"], dict)
        assert isinstance(data["anomaly_count"], int)
        assert isinstance(data["health_score"], dict)
        assert isinstance(data["predictions"], dict)
        assert isinstance(data["recent_insights"], dict)
        assert isinstance(data["spending_trends"], list)
    
    def test_coach_summary_budget_status_structure(self, authenticated_client):
        """Test budget status structure
        
        Requirements: 9.2
        """
        client, user = authenticated_client
        response = client.get("/coach/summary")
        data = response.json()
        
        budget_status = data["budget_status"]
        assert "total_budgets" in budget_status
        assert "budgets_exceeded" in budget_status
        assert "budgets_warning" in budget_status
        assert "total_budget_limit" in budget_status
        assert "total_budget_used" in budget_status
        
        # Should have 2 budgets from sample data
        assert budget_status["total_budgets"] == 2
    
    def test_coach_summary_health_score_structure(self, authenticated_client):
        """Test health score structure
        
        Requirements: 9.2
        """
        client, user = authenticated_client
        response = client.get("/coach/summary")
        data = response.json()
        
        health_score = data["health_score"]
        assert "total_score" in health_score
        assert "components" in health_score
        
        components = health_score["components"]
        assert "budget_adherence_score" in components
        assert "category_balance_score" in components
        assert "spending_stability_score" in components
        assert "savings_potential_score" in components
        assert "anomaly_control_score" in components
        
        # Score should be between 0 and 100
        assert 0 <= health_score["total_score"] <= 100
    
    def test_coach_summary_predictions_structure(self, authenticated_client):
        """Test predictions structure
        
        Requirements: 9.2
        """
        client, user = authenticated_client
        response = client.get("/coach/summary")
        data = response.json()
        
        predictions = data["predictions"]
        assert "month_end_prediction" in predictions
        assert "category_predictions" in predictions
        assert "weekly_prediction" in predictions
        assert "confidence" in predictions
    
    def test_coach_summary_insights_structure(self, authenticated_client):
        """Test insights structure
        
        Requirements: 9.3
        """
        client, user = authenticated_client
        response = client.get("/coach/summary")
        data = response.json()
        
        insights = data["recent_insights"]
        assert "summary" in insights
        assert "warnings" in insights
        assert "suggestions" in insights
        assert "optimization_tips" in insights
    
    def test_coach_summary_spending_trends_structure(self, authenticated_client):
        """Test spending trends structure
        
        Requirements: 9.4
        """
        client, user = authenticated_client
        response = client.get("/coach/summary")
        data = response.json()
        
        trends = data["spending_trends"]
        assert isinstance(trends, list)
        # Should have 31 days of data (last 30 days + today)
        assert len(trends) == 31
        
        # Each trend should have date and total
        if len(trends) > 0:
            trend = trends[0]
            assert "date" in trend
            assert "total" in trend
    
    def test_coach_summary_response_time(self, authenticated_client):
        """Test that response time is under 2 seconds
        
        Requirements: 9.6
        """
        client, user = authenticated_client
        
        start_time = time.time()
        response = client.get("/coach/summary")
        end_time = time.time()
        
        response_time = end_time - start_time
        
        assert response.status_code == 200
        # Response should be under 2 seconds
        assert response_time < 2.0
    
    def test_coach_summary_data_consistency(self, authenticated_client):
        """Test that data is consistent across multiple calls
        
        Requirements: 9.6
        """
        client, user = authenticated_client
        
        # Make two requests
        response1 = client.get("/coach/summary")
        response2 = client.get("/coach/summary")
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        data1 = response1.json()
        data2 = response2.json()
        
        # Data should be consistent
        assert data1["monthly_total"] == data2["monthly_total"]
        assert data1["weekly_total"] == data2["weekly_total"]
        assert data1["anomaly_count"] == data2["anomaly_count"]

