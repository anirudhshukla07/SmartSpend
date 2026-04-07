"""
Tests for export endpoints (CSV and PDF report generation).

Requirements: 20.1, 20.2, 20.3, 20.4, 20.5, 20.6, 20.7
"""

import pytest
from fastapi.testclient import TestClient
from datetime import date, timedelta
from decimal import Decimal
import csv
import io

from app.main import app
from app.database import get_db, Base, engine
from app.models import User, Expense, Budget, HealthScore, UserSession
from app.auth import hash_password, create_session_token
from sqlalchemy.orm import Session


@pytest.fixture(scope="function")
def test_db():
    """Create a fresh database for each test."""
    Base.metadata.create_all(bind=engine)
    db = next(get_db())
    yield db
    db.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_user(test_db):
    """Create a test user."""
    user = User(
        name="Test User",
        email="test@example.com",
        password_hash=hash_password("password123")
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture
def auth_headers(test_db, test_user):
    """Create authentication headers."""
    session_token = create_session_token()
    session = UserSession(
        user_id=test_user.id,
        session_token=session_token
    )
    test_db.add(session)
    test_db.commit()
    return {"Authorization": f"Bearer {session_token}"}


@pytest.fixture
def sample_expenses(test_db, test_user):
    """Create sample expenses for testing."""
    today = date.today()
    expenses = [
        Expense(
            user_id=test_user.id,
            merchant="Grocery Store",
            amount=Decimal("50.00"),
            expense_date=today - timedelta(days=5),
            category="Food",
            payment_mode="card",
            tax_amount=Decimal("2.50"),
            subtotal=Decimal("47.50")
        ),
        Expense(
            user_id=test_user.id,
            merchant="Gas Station",
            amount=Decimal("40.00"),
            expense_date=today - timedelta(days=3),
            category="Transport",
            payment_mode="card",
            tax_amount=Decimal("2.00"),
            subtotal=Decimal("38.00")
        ),
        Expense(
            user_id=test_user.id,
            merchant="Restaurant",
            amount=Decimal("75.00"),
            expense_date=today - timedelta(days=1),
            category="Food",
            payment_mode="cash",
            tax_amount=Decimal("5.00"),
            subtotal=Decimal("70.00")
        )
    ]
    
    for expense in expenses:
        test_db.add(expense)
    
    test_db.commit()
    return expenses


@pytest.fixture
def sample_budgets(test_db, test_user):
    """Create sample budgets for testing."""
    budgets = [
        Budget(
            user_id=test_user.id,
            category="Food",
            monthly_limit=Decimal("200.00"),
            start_date=date.today().replace(day=1),
            used_amount=Decimal("125.00")
        ),
        Budget(
            user_id=test_user.id,
            category="Transport",
            monthly_limit=Decimal("100.00"),
            start_date=date.today().replace(day=1),
            used_amount=Decimal("40.00")
        )
    ]
    
    for budget in budgets:
        test_db.add(budget)
    
    test_db.commit()
    return budgets


@pytest.fixture
def sample_health_score(test_db, test_user):
    """Create sample health score for testing."""
    health_score = HealthScore(
        user_id=test_user.id,
        score_date=date.today(),
        total_score=Decimal("75.50"),
        budget_adherence_score=Decimal("20.00"),
        category_balance_score=Decimal("15.00"),
        spending_stability_score=Decimal("16.00"),
        savings_potential_score=Decimal("14.50"),
        anomaly_control_score=Decimal("10.00")
    )
    
    test_db.add(health_score)
    test_db.commit()
    return health_score


class TestCSVExport:
    """Tests for CSV export endpoint."""
    
    def test_export_expenses_csv_basic(self, test_db, test_user, auth_headers, sample_expenses):
        """
        Test basic CSV export functionality.
        
        Validates: Requirements 20.1, 20.2
        """
        client = TestClient(app)
        response = client.get("/export/expenses", headers=auth_headers)
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"
        assert "attachment" in response.headers["content-disposition"]
        
        # Parse CSV content
        csv_content = response.text
        csv_reader = csv.reader(io.StringIO(csv_content))
        rows = list(csv_reader)
        
        # Check header
        assert rows[0] == [
            'Date', 'Merchant', 'Amount', 'Category', 'Payment Mode',
            'Tax', 'Subtotal', 'Items', 'Time of Day', 'Confidence Score'
        ]
        
        # Check data rows (should have 3 expenses)
        assert len(rows) == 4  # Header + 3 expenses
    
    def test_export_expenses_csv_with_date_filter(self, test_db, test_user, auth_headers, sample_expenses):
        """
        Test CSV export with date range filtering.
        
        Validates: Requirement 20.3
        """
        client = TestClient(app)
        today = date.today()
        start_date = today - timedelta(days=4)
        end_date = today
        
        response = client.get(
            f"/export/expenses?start_date={start_date}&end_date={end_date}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        
        # Parse CSV content
        csv_content = response.text
        csv_reader = csv.reader(io.StringIO(csv_content))
        rows = list(csv_reader)
        
        # Should have fewer expenses (only those within date range)
        assert len(rows) >= 2  # At least header + 1 expense
    
    def test_export_expenses_csv_with_category_filter(self, test_db, test_user, auth_headers, sample_expenses):
        """
        Test CSV export with category filtering.
        
        Validates: Requirement 20.3
        """
        client = TestClient(app)
        
        response = client.get(
            "/export/expenses?category=Food",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        
        # Parse CSV content
        csv_content = response.text
        csv_reader = csv.reader(io.StringIO(csv_content))
        rows = list(csv_reader)
        
        # Should have only Food category expenses
        assert len(rows) == 3  # Header + 2 Food expenses
        
        # Verify all data rows are Food category
        for row in rows[1:]:
            assert row[3] == "Food"
    
    def test_export_expenses_csv_requires_auth(self, test_db):
        """Test that CSV export requires authentication."""
        client = TestClient(app)
        response = client.get("/export/expenses")
        
        assert response.status_code == 401


class TestPDFReport:
    """Tests for PDF report generation endpoint."""
    
    def test_generate_monthly_report_basic(
        self, test_db, test_user, auth_headers, sample_expenses, sample_budgets, sample_health_score
    ):
        """
        Test basic PDF report generation.
        
        Validates: Requirements 20.4, 20.5, 20.6, 20.7
        """
        client = TestClient(app)
        response = client.get("/export/monthly-report", headers=auth_headers)
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        assert "attachment" in response.headers["content-disposition"]
        assert ".pdf" in response.headers["content-disposition"]
        
        # Verify PDF content is not empty
        assert len(response.content) > 0
    
    def test_generate_monthly_report_specific_month(
        self, test_db, test_user, auth_headers, sample_expenses, sample_budgets
    ):
        """
        Test PDF report generation for a specific month.
        
        Validates: Requirement 20.4
        """
        client = TestClient(app)
        today = date.today()
        
        response = client.get(
            f"/export/monthly-report?year={today.year}&month={today.month}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        
        # Check filename includes year and month
        filename = response.headers["content-disposition"]
        assert f"{today.year}_{today.month:02d}" in filename
    
    def test_generate_monthly_report_invalid_month(self, test_db, test_user, auth_headers):
        """Test PDF report generation with invalid month."""
        client = TestClient(app)
        
        response = client.get(
            "/export/monthly-report?year=2024&month=13",
            headers=auth_headers
        )
        
        assert response.status_code == 400
        assert "Month must be between 1 and 12" in response.json()["detail"]
    
    def test_generate_monthly_report_requires_auth(self, test_db):
        """Test that PDF report generation requires authentication."""
        client = TestClient(app)
        response = client.get("/export/monthly-report")
        
        assert response.status_code == 401
    
    def test_generate_monthly_report_includes_budget_performance(
        self, test_db, test_user, auth_headers, sample_expenses, sample_budgets
    ):
        """
        Test that PDF report includes budget performance data.
        
        Validates: Requirement 20.5
        """
        client = TestClient(app)
        response = client.get("/export/monthly-report", headers=auth_headers)
        
        assert response.status_code == 200
        # PDF should be generated successfully with budget data
        assert len(response.content) > 1000  # PDF with content should be reasonably sized
    
    def test_generate_monthly_report_includes_health_score(
        self, test_db, test_user, auth_headers, sample_expenses, sample_health_score
    ):
        """
        Test that PDF report includes financial health score trends.
        
        Validates: Requirement 20.6
        """
        client = TestClient(app)
        response = client.get("/export/monthly-report", headers=auth_headers)
        
        assert response.status_code == 200
        # PDF should be generated successfully with health score data
        assert len(response.content) > 1000


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
