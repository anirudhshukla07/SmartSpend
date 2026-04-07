"""
Tests for Category Intelligence Service

Requirements: 18.1, 18.2, 18.3, 18.4, 18.5, 18.6
"""

import pytest
from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import Expense, Budget, User
from app.services.category_service import CategoryService


@pytest.fixture
def db_session():
    """Create a test database session."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def test_user(db_session):
    """Create a test user."""
    user = User(
        name="Test User",
        email="test@example.com",
        password_hash="hashed_password"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def sample_expenses(db_session, test_user):
    """Create sample expenses for testing."""
    today = date.today()
    expenses = []
    
    # Create expenses over 90 days
    for i in range(30):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Merchant_{i % 5}",
            amount=Decimal("100.00") + Decimal(i),
            expense_date=today - timedelta(days=i),
            category="Food"
        )
        expenses.append(expense)
        db_session.add(expense)
    
    # Add some Transport expenses
    for i in range(15):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Transport_{i % 3}",
            amount=Decimal("50.00") + Decimal(i),
            expense_date=today - timedelta(days=i * 2),
            category="Transport"
        )
        expenses.append(expense)
        db_session.add(expense)
    
    db_session.commit()
    return expenses


def test_calculate_category_averages(db_session, test_user, sample_expenses):
    """
    Test calculating average spending per category over different periods.
    
    Requirements: 18.1
    """
    service = CategoryService(db_session)
    averages = service.calculate_category_averages(test_user.id, "Food")
    
    assert "30_day_average" in averages
    assert "60_day_average" in averages
    assert "90_day_average" in averages
    assert averages["30_day_average"] > 0
    assert isinstance(averages["30_day_average"], float)


def test_get_spending_range(db_session, test_user, sample_expenses):
    """
    Test identifying typical spending range for a category.
    
    Requirements: 18.2
    """
    service = CategoryService(db_session)
    range_data = service.get_spending_range(test_user.id, "Food")
    
    assert "min" in range_data
    assert "max" in range_data
    assert "median" in range_data
    assert "typical_low" in range_data
    assert "typical_high" in range_data
    assert range_data["min"] <= range_data["median"] <= range_data["max"]
    assert range_data["typical_low"] <= range_data["typical_high"]


def test_detect_spending_trend(db_session, test_user, sample_expenses):
    """
    Test detecting spending trends per category.
    
    Requirements: 18.3
    """
    service = CategoryService(db_session)
    trend = service.detect_spending_trend(test_user.id, "Food")
    
    assert "trend" in trend
    assert "percentage_change" in trend
    assert trend["trend"] in ["upward", "downward", "stable"]
    assert isinstance(trend["percentage_change"], float)


def test_get_frequent_merchants(db_session, test_user, sample_expenses):
    """
    Test identifying most frequent merchants per category.
    
    Requirements: 18.4
    """
    service = CategoryService(db_session)
    merchants = service.get_frequent_merchants(test_user.id, "Food", limit=3)
    
    assert isinstance(merchants, list)
    assert len(merchants) <= 3
    if merchants:
        assert "merchant" in merchants[0]
        assert "transaction_count" in merchants[0]
        assert "total_spent" in merchants[0]


def test_suggest_budget_amount(db_session, test_user, sample_expenses):
    """
    Test suggesting budget amounts based on historical spending.
    
    Requirements: 18.5
    """
    service = CategoryService(db_session)
    suggestion = service.suggest_budget_amount(test_user.id, "Food")
    
    assert "suggested_monthly_budget" in suggestion
    assert "based_on_daily_average" in suggestion
    assert "reasoning" in suggestion
    assert suggestion["suggested_monthly_budget"] > 0


def test_suggest_missing_budgets(db_session, test_user, sample_expenses):
    """
    Test suggesting budgets for categories without budgets.
    
    Requirements: 18.6
    """
    service = CategoryService(db_session)
    suggestions = service.suggest_missing_budgets(test_user.id, min_transactions=3)
    
    assert isinstance(suggestions, list)
    # Should suggest budgets for Food and Transport
    assert len(suggestions) >= 2
    
    # Verify suggestion structure
    if suggestions:
        assert "category" in suggestions[0]
        assert "suggested_monthly_budget" in suggestions[0]
        assert "transaction_count" in suggestions[0]


def test_no_suggestions_with_existing_budget(db_session, test_user, sample_expenses):
    """
    Test that no suggestions are made for categories with existing budgets.
    
    Requirements: 18.6
    """
    # Create a budget for Food
    budget = Budget(
        user_id=test_user.id,
        category="Food",
        monthly_limit=Decimal("3000.00"),
        start_date=date.today()
    )
    db_session.add(budget)
    db_session.commit()
    
    service = CategoryService(db_session)
    suggestions = service.suggest_missing_budgets(test_user.id, min_transactions=3)
    
    # Should not suggest budget for Food since it already exists
    food_suggestions = [s for s in suggestions if s["category"] == "Food"]
    assert len(food_suggestions) == 0


def test_get_category_intelligence_summary(db_session, test_user, sample_expenses):
    """
    Test getting comprehensive category intelligence summary.
    
    Requirements: 18.1, 18.2, 18.3, 18.4, 18.5, 18.6
    """
    service = CategoryService(db_session)
    summary = service.get_category_intelligence_summary(test_user.id)
    
    assert "category_averages" in summary
    assert "spending_ranges" in summary
    assert "spending_trends" in summary
    assert "frequent_merchants" in summary
    assert "budget_suggestions" in summary
    
    # Verify data for Food category
    assert "Food" in summary["category_averages"]
    assert "Food" in summary["spending_ranges"]
    assert "Food" in summary["spending_trends"]
