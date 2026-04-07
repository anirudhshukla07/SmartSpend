"""
Tests for Prediction Service

Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 17.1, 17.2, 17.3, 17.4, 17.5, 17.6, 17.7
"""

import pytest
from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import User, Expense, Budget, Prediction
from app.services.prediction_service import PredictionService, calculate_predictions


@pytest.fixture
def db_session():
    """Create a test database session."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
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
def test_expenses(db_session, test_user):
    """Create test expenses for the current month."""
    today = date.today()
    expenses = []
    
    # Create expenses for the past 15 days
    for i in range(15):
        expense_date = today - timedelta(days=i)
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Merchant {i}",
            amount=Decimal("50.00"),
            expense_date=expense_date,
            category="Food" if i % 2 == 0 else "Transport"
        )
        expenses.append(expense)
        db_session.add(expense)
    
    db_session.commit()
    return expenses


@pytest.fixture
def test_budget(db_session, test_user):
    """Create a test budget."""
    budget = Budget(
        user_id=test_user.id,
        category="Food",
        monthly_limit=Decimal("500.00"),
        start_date=date.today().replace(day=1)
    )
    db_session.add(budget)
    db_session.commit()
    db_session.refresh(budget)
    return budget


def test_calculate_predictions(db_session, test_user, test_expenses, test_budget):
    """Test that calculate_predictions returns all required data."""
    predictions = calculate_predictions(test_user.id, db_session)
    
    assert "month_end_prediction" in predictions
    assert "category_predictions" in predictions
    assert "weekly_prediction" in predictions
    assert "confidence" in predictions


def test_month_end_prediction(db_session, test_user, test_expenses):
    """Test month-end prediction calculation."""
    service = PredictionService(db_session)
    prediction = service._calculate_month_end_prediction(test_user.id)
    
    assert "current_month_total" in prediction
    assert "average_daily_spending" in prediction
    assert "days_remaining" in prediction
    assert "month_end_total" in prediction
    
    # Verify calculations
    assert prediction["current_month_total"] > 0
    assert prediction["average_daily_spending"] > 0
    assert prediction["month_end_total"] >= prediction["current_month_total"]


def test_category_predictions(db_session, test_user, test_expenses, test_budget):
    """Test category-level predictions."""
    service = PredictionService(db_session)
    predictions = service._calculate_category_predictions(test_user.id)
    
    assert "category_paces" in predictions
    assert "highest_pace_category" in predictions
    assert "categories_exceeding_budget" in predictions
    
    # Verify category paces
    assert len(predictions["category_paces"]) > 0
    for pace in predictions["category_paces"]:
        assert "category" in pace
        assert "current_spending" in pace
        assert "daily_pace" in pace
        assert "projected_month_end" in pace


def test_weekly_prediction(db_session, test_user, test_expenses):
    """Test weekly prediction calculation."""
    service = PredictionService(db_session)
    prediction = service._calculate_weekly_prediction(test_user.id)
    
    assert "last_7_days_total" in prediction
    assert "last_7_days_average" in prediction
    assert "next_week_estimated_spend" in prediction
    
    # Verify calculations
    assert prediction["last_7_days_total"] > 0
    assert prediction["next_week_estimated_spend"] == prediction["last_7_days_total"]


def test_prediction_confidence_high(db_session, test_user, test_expenses):
    """Test prediction confidence with sufficient data (>14 days)."""
    service = PredictionService(db_session)
    confidence = service._calculate_prediction_confidence(test_user.id)
    
    assert confidence["confidence_level"] == "high"
    assert confidence["days_of_data"] >= 14
    assert "reason" in confidence


def test_prediction_confidence_low(db_session, test_user):
    """Test prediction confidence with insufficient data (<7 days)."""
    # Create only 3 days of expenses
    today = date.today()
    for i in range(3):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Merchant {i}",
            amount=Decimal("50.00"),
            expense_date=today - timedelta(days=i),
            category="Food"
        )
        db_session.add(expense)
    db_session.commit()
    
    service = PredictionService(db_session)
    confidence = service._calculate_prediction_confidence(test_user.id)
    
    assert confidence["confidence_level"] == "low"
    assert confidence["days_of_data"] < 7


def test_prediction_confidence_medium(db_session, test_user):
    """Test prediction confidence with medium data (7-14 days)."""
    # Create 10 days of expenses
    today = date.today()
    for i in range(10):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Merchant {i}",
            amount=Decimal("50.00"),
            expense_date=today - timedelta(days=i),
            category="Food"
        )
        db_session.add(expense)
    db_session.commit()
    
    service = PredictionService(db_session)
    confidence = service._calculate_prediction_confidence(test_user.id)
    
    assert confidence["confidence_level"] == "medium"
    assert 7 <= confidence["days_of_data"] <= 14


def test_store_prediction(db_session, test_user):
    """Test storing a prediction for accuracy tracking."""
    service = PredictionService(db_session)
    service.store_prediction(test_user.id, "month_end", 1000.0)
    
    # Verify prediction was stored
    prediction = db_session.query(Prediction).filter(
        Prediction.user_id == test_user.id,
        Prediction.prediction_type == "month_end"
    ).first()
    
    assert prediction is not None
    assert prediction.predicted_amount == Decimal("1000.00")
    assert prediction.actual_amount is None


def test_category_exceeding_budget(db_session, test_user, test_budget):
    """Test detection of categories that will exceed budget."""
    # Create expenses that will exceed the budget
    today = date.today()
    first_day = today.replace(day=1)
    
    # Add expenses totaling 600 (exceeds 500 budget)
    for i in range(12):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Restaurant {i}",
            amount=Decimal("50.00"),
            expense_date=first_day + timedelta(days=i),
            category="Food"
        )
        db_session.add(expense)
    db_session.commit()
    
    service = PredictionService(db_session)
    predictions = service._calculate_category_predictions(test_user.id)
    
    # Should detect Food category will exceed budget
    exceeding = predictions["categories_exceeding_budget"]
    assert len(exceeding) > 0
    assert any(cat["category"] == "Food" for cat in exceeding)


def test_highest_pace_category(db_session, test_user):
    """Test identification of category with highest spending pace."""
    today = date.today()
    
    # Create expenses with different paces
    for i in range(5):
        # Food: 100/day
        db_session.add(Expense(
            user_id=test_user.id,
            merchant="Restaurant",
            amount=Decimal("100.00"),
            expense_date=today - timedelta(days=i),
            category="Food"
        ))
        
        # Transport: 20/day
        db_session.add(Expense(
            user_id=test_user.id,
            merchant="Uber",
            amount=Decimal("20.00"),
            expense_date=today - timedelta(days=i),
            category="Transport"
        ))
    
    db_session.commit()
    
    service = PredictionService(db_session)
    predictions = service._calculate_category_predictions(test_user.id)
    
    highest = predictions["highest_pace_category"]
    assert highest is not None
    assert highest["category"] == "Food"
    assert highest["daily_pace"] > 60  # Should be significantly higher than Transport (20/day)
