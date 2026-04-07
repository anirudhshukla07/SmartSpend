"""
Tests for analytics service functions.

Requirements: 12.1, 12.2, 12.3, 12.4, 12.5, 12.6, 12.7
"""
import pytest
from datetime import datetime, date, time, timedelta
from decimal import Decimal
from unittest.mock import Mock, MagicMock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import Expense
from app.services.analytics_service import (
    get_spending_trends,
    get_category_breakdown,
    get_weekday_weekend_comparison,
    get_month_comparison,
    get_time_distribution
)

# Setup test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_analytics.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def setup_database():
    """Create tables and clean up after each test."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_user_with_expenses(setup_database):
    """Create a test user with sample expenses."""
    db = TestingSessionLocal()
    
    user_id = 1  # Simple user ID for testing
    
    # Create sample expenses
    today = date.today()
    expenses = [
        # Recent expenses for trends
        Expense(user_id=user_id, merchant="Store A", amount=Decimal("50.00"), 
                expense_date=today - timedelta(days=1), category="Food", time_of_day=time(12, 30)),
        Expense(user_id=user_id, merchant="Store B", amount=Decimal("100.00"), 
                expense_date=today - timedelta(days=2), category="Shopping", time_of_day=time(18, 0)),
        Expense(user_id=user_id, merchant="Store C", amount=Decimal("30.00"), 
                expense_date=today - timedelta(days=3), category="Food", time_of_day=time(19, 30)),
        
        # Weekend expenses (assuming today is a weekday)
        Expense(user_id=user_id, merchant="Store D", amount=Decimal("75.00"), 
                expense_date=today - timedelta(days=5), category="Entertainment", time_of_day=time(20, 0)),
        
        # Previous month expenses
        Expense(user_id=user_id, merchant="Store E", amount=Decimal("200.00"), 
                expense_date=today.replace(day=1) - timedelta(days=5), category="Bills", time_of_day=time(10, 0)),
    ]
    
    for expense in expenses:
        db.add(expense)
    db.commit()
    
    yield db, user_id
    db.close()

def test_spending_trends_service(test_user_with_expenses):
    """Test get_spending_trends service function."""
    db, user_id = test_user_with_expenses
    
    trends = get_spending_trends(db, user_id)
    
    assert isinstance(trends, list)
    # Should have at least some daily data
    assert len(trends) > 0
    
    # Check structure of trend items
    if len(trends) > 0:
        trend = trends[0]
        assert "date" in trend
        assert "total" in trend
        assert isinstance(trend["total"], float)

def test_spending_trends_with_date_filter(test_user_with_expenses):
    """Test get_spending_trends with date range filtering."""
    db, user_id = test_user_with_expenses
    
    today = date.today()
    start_date = today - timedelta(days=7)
    end_date = today
    
    trends = get_spending_trends(db, user_id, start_date, end_date)
    
    assert isinstance(trends, list)
    # All dates should be within range
    for trend in trends:
        trend_date = datetime.fromisoformat(trend["date"]).date()
        assert start_date <= trend_date <= end_date

def test_category_breakdown_service(test_user_with_expenses):
    """Test get_category_breakdown service function."""
    db, user_id = test_user_with_expenses
    
    categories = get_category_breakdown(db, user_id)
    
    assert isinstance(categories, list)
    
    # Check structure and percentages
    total_percentage = 0
    for category in categories:
        assert "category" in category
        assert "total" in category
        assert "percentage" in category
        assert category["percentage"] >= 0
        total_percentage += category["percentage"]
    
    # Total percentage should be approximately 100 (allowing for rounding)
    if len(categories) > 0:
        assert 99 <= total_percentage <= 101

def test_weekday_weekend_comparison_service(test_user_with_expenses):
    """Test get_weekday_weekend_comparison service function."""
    db, user_id = test_user_with_expenses
    
    comparison = get_weekday_weekend_comparison(db, user_id)
    
    # Check all required fields
    assert "weekday_total" in comparison
    assert "weekend_total" in comparison
    assert "weekday_average" in comparison
    assert "weekend_average" in comparison
    assert "weekday_count" in comparison
    assert "weekend_count" in comparison
    
    # Check types
    assert isinstance(comparison["weekday_total"], (int, float))
    assert isinstance(comparison["weekend_total"], (int, float))
    assert comparison["weekday_count"] >= 0
    assert comparison["weekend_count"] >= 0

def test_month_comparison_service(test_user_with_expenses):
    """Test get_month_comparison service function."""
    db, user_id = test_user_with_expenses
    
    comparison = get_month_comparison(db, user_id)
    
    # Check all required fields
    assert "current_month" in comparison
    assert "current_month_total" in comparison
    assert "previous_month" in comparison
    assert "previous_month_total" in comparison
    assert "difference" in comparison
    assert "percentage_change" in comparison
    
    # Check month format (YYYY-MM)
    assert len(comparison["current_month"]) == 7
    assert len(comparison["previous_month"]) == 7

def test_time_distribution_service(test_user_with_expenses):
    """Test get_time_distribution service function."""
    db, user_id = test_user_with_expenses
    
    distribution = get_time_distribution(db, user_id)
    
    assert isinstance(distribution, list)
    
    # Should have 24 hours (0-23)
    assert len(distribution) == 24
    
    # Check structure
    for item in distribution:
        assert "hour" in item
        assert "total" in item
        assert 0 <= item["hour"] <= 23
        assert item["total"] >= 0

def test_category_breakdown_with_date_filter(test_user_with_expenses):
    """Test get_category_breakdown with date range filtering."""
    db, user_id = test_user_with_expenses
    
    today = date.today()
    start_date = today - timedelta(days=7)
    end_date = today
    
    categories = get_category_breakdown(db, user_id, start_date, end_date)
    
    assert isinstance(categories, list)
    # Should have categories
    assert len(categories) > 0

def test_empty_expenses():
    """Test analytics functions with no expenses."""
    db = TestingSessionLocal()
    Base.metadata.create_all(bind=engine)
    
    user_id = 999  # Non-existent user
    
    # Test all functions with empty data
    trends = get_spending_trends(db, user_id)
    assert trends == []
    
    categories = get_category_breakdown(db, user_id)
    assert categories == []
    
    comparison = get_weekday_weekend_comparison(db, user_id)
    assert comparison["weekday_total"] == 0.0
    assert comparison["weekend_total"] == 0.0
    
    month_comp = get_month_comparison(db, user_id)
    assert month_comp["current_month_total"] == 0.0
    assert month_comp["previous_month_total"] == 0.0
    
    distribution = get_time_distribution(db, user_id)
    assert len(distribution) == 24
    assert all(item["total"] == 0.0 for item in distribution)
    
    db.close()
    Base.metadata.drop_all(bind=engine)
