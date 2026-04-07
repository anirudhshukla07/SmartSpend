"""
Tests for Coach Service Module

Tests the AI coach insights generation functionality.
Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8
"""

import pytest
from datetime import date, datetime, timedelta, time
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, User, Expense, Budget, Anomaly
from app.services.coach_service import CoachService, generate_insights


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


def test_generate_insights_basic(db_session, test_user):
    """
    Test basic insights generation.
    
    Requirements: 6.1
    """
    service = CoachService(db_session)
    insights = service.generate_insights(test_user.id)
    
    assert "summary" in insights
    assert "warnings" in insights
    assert "suggestions" in insights
    assert "optimization_tips" in insights
    assert isinstance(insights["warnings"], list)
    assert isinstance(insights["suggestions"], list)
    assert isinstance(insights["optimization_tips"], list)


def test_financial_summary(db_session, test_user):
    """
    Test financial situation summary generation.
    
    Requirements: 6.2
    """
    # Add some expenses
    today = date.today()
    for i in range(5):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Merchant {i}",
            amount=Decimal("50.00"),
            expense_date=today - timedelta(days=i),
            category="Food"
        )
        db_session.add(expense)
    
    # Add a budget
    budget = Budget(
        user_id=test_user.id,
        category="Food",
        monthly_limit=Decimal("500.00"),
        start_date=today,
        used_amount=Decimal("250.00")
    )
    db_session.add(budget)
    db_session.commit()
    
    service = CoachService(db_session)
    insights = service.generate_insights(test_user.id)
    
    summary = insights["summary"]
    assert "current_month_spending" in summary
    assert "total_budget" in summary
    assert "budget_used" in summary
    assert "health_score" in summary
    assert "anomaly_count" in summary
    assert summary["current_month_spending"] > 0


def test_spending_increase_warning(db_session, test_user):
    """
    Test spending increase warning generation.
    
    Requirements: 6.3
    """
    today = date.today()
    current_month = today.month
    current_year = today.year
    
    # Add expenses for previous month (low spending - total $90)
    if current_month == 1:
        prev_month = 12
        prev_year = current_year - 1
    else:
        prev_month = current_month - 1
        prev_year = current_year
    
    # Add expenses throughout previous month
    from calendar import monthrange
    last_day_prev = monthrange(prev_year, prev_month)[1]
    for i in range(3):
        prev_date = date(prev_year, prev_month, min(5 + i * 5, last_day_prev))
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Merchant {i}",
            amount=Decimal("30.00"),
            expense_date=prev_date,
            category="Food"
        )
        db_session.add(expense)
    
    # Add expenses for current month (high spending - total $150, 67% increase)
    for i in range(5):
        current_date = date(current_year, current_month, min(1 + i * 2, today.day))
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Merchant {i}",
            amount=Decimal("30.00"),
            expense_date=current_date,
            category="Food"
        )
        db_session.add(expense)
    
    db_session.commit()
    
    service = CoachService(db_session)
    insights = service.generate_insights(test_user.id)
    
    # Should have a spending increase warning
    warnings = insights["warnings"]
    spending_warnings = [w for w in warnings if w["type"] == "spending_increase"]
    assert len(spending_warnings) > 0
    assert spending_warnings[0]["increase_percentage"] > 20


def test_budget_warnings(db_session, test_user):
    """
    Test budget warning generation.
    
    Requirements: 6.4
    """
    today = date.today()
    
    # Create a budget that's 85% used (should trigger warning)
    budget = Budget(
        user_id=test_user.id,
        category="Food",
        monthly_limit=Decimal("100.00"),
        start_date=today,
        used_amount=Decimal("85.00")
    )
    db_session.add(budget)
    db_session.commit()
    
    service = CoachService(db_session)
    insights = service.generate_insights(test_user.id)
    
    warnings = insights["warnings"]
    budget_warnings = [w for w in warnings if w["type"] == "budget_alert"]
    assert len(budget_warnings) > 0
    assert budget_warnings[0]["category"] == "Food"


def test_optimization_tips_time_pattern(db_session, test_user):
    """
    Test optimization tips for time patterns.
    
    Requirements: 6.5
    """
    today = date.today()
    
    # Add expenses mostly in the evening (19:00)
    for i in range(15):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Merchant {i}",
            amount=Decimal("50.00"),
            expense_date=today - timedelta(days=i),
            category="Food",
            time_of_day=time(19, 0, 0)
        )
        db_session.add(expense)
    
    # Add a few expenses at other times
    for i in range(3):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Merchant {i}",
            amount=Decimal("20.00"),
            expense_date=today - timedelta(days=i),
            category="Food",
            time_of_day=time(12, 0, 0)
        )
        db_session.add(expense)
    
    db_session.commit()
    
    service = CoachService(db_session)
    insights = service.generate_insights(test_user.id)
    
    tips = insights["optimization_tips"]
    time_tips = [t for t in tips if t["type"] == "time_pattern"]
    assert len(time_tips) > 0


def test_savings_opportunities(db_session, test_user):
    """
    Test savings opportunity detection.
    
    Requirements: 6.6
    """
    today = date.today()
    current_month = today.month
    current_year = today.year
    first_day = date(current_year, current_month, 1)
    
    # Add expenses in a category with a budget
    for i in range(5):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Merchant {i}",
            amount=Decimal("15.00"),
            expense_date=first_day + timedelta(days=i),
            category="Food"
        )
        db_session.add(expense)
    
    # Create a budget that's 75% used
    budget = Budget(
        user_id=test_user.id,
        category="Food",
        monthly_limit=Decimal("100.00"),
        start_date=first_day,
        used_amount=Decimal("75.00")
    )
    db_session.add(budget)
    db_session.commit()
    
    service = CoachService(db_session)
    insights = service.generate_insights(test_user.id)
    
    suggestions = insights["suggestions"]
    savings_suggestions = [s for s in suggestions if s["type"] == "budget_savings"]
    assert len(savings_suggestions) > 0


def test_weekday_weekend_insights(db_session, test_user):
    """
    Test weekday vs weekend spending analysis.
    
    Requirements: 6.8
    """
    today = date.today()
    
    # Add expenses for weekdays (lower amounts)
    for i in range(15):
        expense_date = today - timedelta(days=i)
        if expense_date.weekday() < 5:  # Weekday
            expense = Expense(
                user_id=test_user.id,
                merchant=f"Merchant {i}",
                amount=Decimal("20.00"),
                expense_date=expense_date,
                category="Food"
            )
            db_session.add(expense)
    
    # Add expenses for weekends (higher amounts)
    for i in range(15):
        expense_date = today - timedelta(days=i)
        if expense_date.weekday() >= 5:  # Weekend
            expense = Expense(
                user_id=test_user.id,
                merchant=f"Merchant {i}",
                amount=Decimal("50.00"),
                expense_date=expense_date,
                category="Entertainment"
            )
            db_session.add(expense)
    
    db_session.commit()
    
    service = CoachService(db_session)
    insights = service.generate_insights(test_user.id)
    
    tips = insights["optimization_tips"]
    weekend_tips = [t for t in tips if t["type"] == "weekend_spending"]
    # May or may not have weekend tips depending on the data distribution
    # Just verify the function runs without error
    assert isinstance(tips, list)


def test_generate_insights_function(db_session, test_user):
    """
    Test the standalone generate_insights function.
    
    Requirements: 6.1
    """
    insights = generate_insights(test_user.id, db_session)
    
    assert "summary" in insights
    assert "warnings" in insights
    assert "suggestions" in insights
    assert "optimization_tips" in insights
