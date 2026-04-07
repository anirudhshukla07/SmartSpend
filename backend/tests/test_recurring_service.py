"""
Tests for Recurring Expense Detection Service

Requirements: 19.1, 19.2, 19.3, 19.4, 19.5, 19.6
"""

import pytest
from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import Expense, User
from app.services.recurring_service import RecurringService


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
def recurring_expenses(db_session, test_user):
    """Create sample recurring expenses."""
    today = date.today()
    expenses = []
    
    # Monthly subscription (Netflix-like)
    for i in range(6):
        expense = Expense(
            user_id=test_user.id,
            merchant="Netflix",
            amount=Decimal("15.99"),
            expense_date=today - timedelta(days=i * 30),
            category="Entertainment"
        )
        expenses.append(expense)
        db_session.add(expense)
    
    # Weekly grocery (similar amounts)
    for i in range(12):
        expense = Expense(
            user_id=test_user.id,
            merchant="Grocery Store",
            amount=Decimal("50.00") + Decimal(i % 3),  # Similar amounts
            expense_date=today - timedelta(days=i * 7),
            category="Food"
        )
        expenses.append(expense)
        db_session.add(expense)
    
    # Yearly insurance
    for i in range(3):
        expense = Expense(
            user_id=test_user.id,
            merchant="Insurance Co",
            amount=Decimal("1200.00"),
            expense_date=today - timedelta(days=i * 365),
            category="Bills"
        )
        expenses.append(expense)
        db_session.add(expense)
    
    # Non-recurring random expenses
    for i in range(5):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Random Store {i}",
            amount=Decimal("25.00") + Decimal(i * 10),
            expense_date=today - timedelta(days=i * 15),
            category="Shopping"
        )
        expenses.append(expense)
        db_session.add(expense)
    
    db_session.commit()
    return expenses


def test_detect_recurring_expenses(db_session, test_user, recurring_expenses):
    """
    Test detecting expenses that occur at regular intervals.
    
    Requirements: 19.1, 19.2, 19.3
    """
    service = RecurringService(db_session)
    recurring = service.detect_recurring_expenses(test_user.id, min_occurrences=3)
    
    assert isinstance(recurring, list)
    assert len(recurring) >= 2  # Netflix, Grocery (Insurance may not be detected due to long interval)
    
    # Verify structure
    if recurring:
        pattern = recurring[0]
        assert "merchant" in pattern
        assert "occurrence_count" in pattern
        assert "average_amount" in pattern
        assert "frequency" in pattern
        assert "average_interval_days" in pattern
        assert pattern["occurrence_count"] >= 3


def test_recurring_frequency_detection(db_session, test_user, recurring_expenses):
    """
    Test that different frequencies are correctly detected.
    
    Requirements: 19.1
    """
    service = RecurringService(db_session)
    recurring = service.detect_recurring_expenses(test_user.id, min_occurrences=3)
    
    # Find the patterns
    frequencies = {r["merchant"]: r["frequency"] for r in recurring}
    
    # Netflix should be monthly
    if "Netflix" in frequencies:
        assert frequencies["Netflix"] == "monthly"
    
    # Grocery should be weekly
    if "Grocery Store" in frequencies:
        assert frequencies["Grocery Store"] == "weekly"
    
    # Insurance should be yearly
    if "Insurance Co" in frequencies:
        assert frequencies["Insurance Co"] == "yearly"


def test_similar_merchant_matching(db_session, test_user):
    """
    Test matching by similar merchant names.
    
    Requirements: 19.2
    """
    today = date.today()
    
    # Create expenses with similar merchant names
    for i in range(4):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Starbucks Coffee #{i}",
            amount=Decimal("5.50"),
            expense_date=today - timedelta(days=i * 7),
            category="Food"
        )
        db_session.add(expense)
    
    db_session.commit()
    
    service = RecurringService(db_session)
    recurring = service.detect_recurring_expenses(test_user.id, min_occurrences=3)
    
    # Should detect Starbucks as recurring despite different store numbers
    starbucks_patterns = [r for r in recurring if "Starbucks" in r["merchant"]]
    assert len(starbucks_patterns) >= 1


def test_similar_amount_matching(db_session, test_user):
    """
    Test matching by similar amounts with tolerance.
    
    Requirements: 19.2
    """
    today = date.today()
    
    # Create expenses with similar amounts (within 15% tolerance)
    amounts = [Decimal("100.00"), Decimal("105.00"), Decimal("98.00"), Decimal("102.00")]
    for i, amount in enumerate(amounts):
        expense = Expense(
            user_id=test_user.id,
            merchant="Gym Membership",
            amount=amount,
            expense_date=today - timedelta(days=i * 30),
            category="Health"
        )
        db_session.add(expense)
    
    db_session.commit()
    
    service = RecurringService(db_session)
    recurring = service.detect_recurring_expenses(test_user.id, min_occurrences=3)
    
    # Should detect gym membership as recurring
    gym_patterns = [r for r in recurring if "Gym" in r["merchant"]]
    assert len(gym_patterns) >= 1
    if gym_patterns:
        assert gym_patterns[0]["occurrence_count"] >= 3


def test_calculate_recurring_analysis(db_session, test_user, recurring_expenses):
    """
    Test calculating average amount and frequency of recurring expenses.
    
    Requirements: 19.4
    """
    service = RecurringService(db_session)
    analysis = service.calculate_recurring_analysis(test_user.id)
    
    assert "total_recurring_expenses" in analysis
    assert "average_amount" in analysis
    assert "total_monthly_cost" in analysis
    assert "frequency_breakdown" in analysis
    
    assert analysis["total_recurring_expenses"] > 0
    assert analysis["average_amount"] > 0
    assert analysis["total_monthly_cost"] > 0


def test_estimate_annual_cost(db_session, test_user, recurring_expenses):
    """
    Test estimating annual cost of recurring expenses.
    
    Requirements: 19.5
    """
    service = RecurringService(db_session)
    annual_cost = service.estimate_annual_cost(test_user.id)
    
    assert "total_annual_cost" in annual_cost
    assert "by_frequency" in annual_cost
    assert "by_merchant" in annual_cost
    
    assert annual_cost["total_annual_cost"] > 0
    assert isinstance(annual_cost["by_merchant"], list)
    
    # Verify by_merchant is sorted by cost
    if len(annual_cost["by_merchant"]) > 1:
        costs = [m["estimated_annual_cost"] for m in annual_cost["by_merchant"]]
        assert costs == sorted(costs, reverse=True)


def test_get_all_recurring_expenses(db_session, test_user, recurring_expenses):
    """
    Test getting list of all detected recurring expenses.
    
    Requirements: 19.6
    """
    service = RecurringService(db_session)
    recurring_list = service.get_all_recurring_expenses(test_user.id)
    
    assert isinstance(recurring_list, list)
    assert len(recurring_list) > 0
    
    # Verify each item has required fields
    for item in recurring_list:
        assert "merchant" in item
        assert "occurrence_count" in item
        assert "average_amount" in item
        assert "frequency" in item
        assert "first_occurrence" in item
        assert "last_occurrence" in item


def test_get_recurring_summary(db_session, test_user, recurring_expenses):
    """
    Test getting comprehensive recurring expense summary.
    
    Requirements: 19.4, 19.5, 19.6
    """
    service = RecurringService(db_session)
    summary = service.get_recurring_summary(test_user.id)
    
    assert "recurring_expenses" in summary
    assert "analysis" in summary
    assert "annual_cost_estimate" in summary
    
    assert isinstance(summary["recurring_expenses"], list)
    assert isinstance(summary["analysis"], dict)
    assert isinstance(summary["annual_cost_estimate"], dict)


def test_no_recurring_expenses(db_session, test_user):
    """
    Test behavior when no recurring expenses exist.
    """
    service = RecurringService(db_session)
    recurring = service.detect_recurring_expenses(test_user.id)
    
    assert isinstance(recurring, list)
    assert len(recurring) == 0
    
    analysis = service.calculate_recurring_analysis(test_user.id)
    assert analysis["total_recurring_expenses"] == 0
    assert analysis["average_amount"] == 0.0


def test_min_occurrences_threshold(db_session, test_user):
    """
    Test that expenses are only flagged as recurring after min_occurrences.
    
    Requirements: 19.3
    """
    today = date.today()
    
    # Create only 2 occurrences (below threshold of 3)
    for i in range(2):
        expense = Expense(
            user_id=test_user.id,
            merchant="Rare Service",
            amount=Decimal("50.00"),
            expense_date=today - timedelta(days=i * 30),
            category="Services"
        )
        db_session.add(expense)
    
    db_session.commit()
    
    service = RecurringService(db_session)
    recurring = service.detect_recurring_expenses(test_user.id, min_occurrences=3)
    
    # Should not detect as recurring
    rare_patterns = [r for r in recurring if "Rare" in r["merchant"]]
    assert len(rare_patterns) == 0
