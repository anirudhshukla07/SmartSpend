"""
Unit tests for Anomaly Detection Service

Tests amount-based, time-based, and merchant-based anomaly detection.
Requirements: 3.2, 3.3, 3.4, 3.5, 3.7
"""

import pytest
from datetime import date, time, datetime, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session
from app.models import Expense, User, Anomaly
from app.services.anomaly_service import detect_anomalies
from app.database import SessionLocal


@pytest.fixture
def db_session():
    """Create a database session for testing"""
    db = SessionLocal()
    try:
        yield db
    finally:
        # Clean up test data
        db.rollback()
        db.close()


@pytest.fixture
def test_user(db_session: Session):
    """Create a test user"""
    user = User(
        name="Test User",
        email=f"test_anomaly_service_{datetime.now().timestamp()}@example.com",
        password_hash="hashed_password"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_amount_based_anomaly_category_average(db_session: Session, test_user: User):
    """Test amount-based anomaly detection using category average"""
    # Create historical expenses in the same category
    for i in range(5):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Store {i}",
            amount=Decimal("50.00"),
            expense_date=date.today() - timedelta(days=i+1),
            category="Food"
        )
        db_session.add(expense)
    db_session.commit()
    
    # Create a new expense that exceeds 2x category average (50 * 2 = 100)
    new_expense = Expense(
        user_id=test_user.id,
        merchant="Expensive Restaurant",
        amount=Decimal("150.00"),  # 3x the average
        expense_date=date.today(),
        category="Food"
    )
    db_session.add(new_expense)
    db_session.commit()
    db_session.refresh(new_expense)
    
    # Detect anomalies
    anomalies = detect_anomalies(db_session, new_expense, test_user.id)
    
    # Should detect amount-based anomaly
    assert len(anomalies) > 0
    amount_anomalies = [a for a in anomalies if a.anomaly_type == "amount-based"]
    assert len(amount_anomalies) == 1
    assert amount_anomalies[0].severity in ["low", "medium", "high"]
    assert "category" in amount_anomalies[0].reason.lower()
    assert new_expense.is_anomalous is True


def test_amount_based_anomaly_overall_average(db_session: Session, test_user: User):
    """Test amount-based anomaly detection using overall average"""
    # Create historical expenses in different categories
    categories = ["Food", "Transport", "Shopping"]
    for i, category in enumerate(categories):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Store {i}",
            amount=Decimal("30.00"),
            expense_date=date.today() - timedelta(days=i+1),
            category=category
        )
        db_session.add(expense)
    db_session.commit()
    
    # Create a new expense in a new category that exceeds 2x overall average
    new_expense = Expense(
        user_id=test_user.id,
        merchant="Expensive Store",
        amount=Decimal("100.00"),  # More than 2x the overall average of 30
        expense_date=date.today(),
        category="Entertainment"
    )
    db_session.add(new_expense)
    db_session.commit()
    db_session.refresh(new_expense)
    
    # Detect anomalies
    anomalies = detect_anomalies(db_session, new_expense, test_user.id)
    
    # Should detect amount-based anomaly
    amount_anomalies = [a for a in anomalies if a.anomaly_type == "amount-based"]
    assert len(amount_anomalies) == 1
    assert "overall average" in amount_anomalies[0].reason.lower()


def test_amount_based_severity_levels(db_session: Session, test_user: User):
    """Test that severity levels are assigned correctly based on amount"""
    # Test low severity (2-3x average)
    # Create baseline expenses with average of 50
    for i in range(5):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Store {i}",
            amount=Decimal("50.00"),
            expense_date=date.today() - timedelta(days=i+1),
            category="Food"
        )
        db_session.add(expense)
    db_session.commit()
    
    low_expense = Expense(
        user_id=test_user.id,
        merchant="Store",
        amount=Decimal("120.00"),  # 2.4x average
        expense_date=date.today(),
        category="Food"
    )
    db_session.add(low_expense)
    db_session.commit()
    db_session.refresh(low_expense)
    
    anomalies = detect_anomalies(db_session, low_expense, test_user.id)
    amount_anomalies = [a for a in anomalies if a.anomaly_type == "amount-based"]
    assert len(amount_anomalies) == 1
    assert amount_anomalies[0].severity == "low"


def test_amount_based_severity_medium(db_session: Session, test_user: User):
    """Test medium severity for amount-based anomalies"""
    # Create baseline expenses with average of 50
    for i in range(5):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Store {i}",
            amount=Decimal("50.00"),
            expense_date=date.today() - timedelta(days=i+1),
            category="Shopping"
        )
        db_session.add(expense)
    db_session.commit()
    
    # Test medium severity (3-5x average)
    medium_expense = Expense(
        user_id=test_user.id,
        merchant="Store",
        amount=Decimal("200.00"),  # 4x average
        expense_date=date.today(),
        category="Shopping"
    )
    db_session.add(medium_expense)
    db_session.commit()
    db_session.refresh(medium_expense)
    
    anomalies = detect_anomalies(db_session, medium_expense, test_user.id)
    amount_anomalies = [a for a in anomalies if a.anomaly_type == "amount-based"]
    assert len(amount_anomalies) == 1
    assert amount_anomalies[0].severity == "medium"


def test_amount_based_severity_high(db_session: Session, test_user: User):
    """Test high severity for amount-based anomalies"""
    # Create baseline expenses with average of 50
    for i in range(5):
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Store {i}",
            amount=Decimal("50.00"),
            expense_date=date.today() - timedelta(days=i+1),
            category="Transport"
        )
        db_session.add(expense)
    db_session.commit()
    
    # Test high severity (>5x average)
    high_expense = Expense(
        user_id=test_user.id,
        merchant="Store",
        amount=Decimal("300.00"),  # 6x average
        expense_date=date.today(),
        category="Transport"
    )
    db_session.add(high_expense)
    db_session.commit()
    db_session.refresh(high_expense)
    
    anomalies = detect_anomalies(db_session, high_expense, test_user.id)
    amount_anomalies = [a for a in anomalies if a.anomaly_type == "amount-based"]
    assert len(amount_anomalies) == 1
    assert amount_anomalies[0].severity == "high"


def test_time_based_anomaly_unusual_hours(db_session: Session, test_user: User):
    """Test time-based anomaly detection for unusual hours"""
    # Create historical expenses during normal hours (9 AM - 9 PM)
    for hour in [9, 12, 15, 18, 21]:
        expense = Expense(
            user_id=test_user.id,
            merchant="Store",
            amount=Decimal("50.00"),
            expense_date=date.today() - timedelta(days=1),
            category="Food",
            time_of_day=time(hour, 0, 0)
        )
        db_session.add(expense)
    db_session.commit()
    
    # Create expense at unusual hour (3 AM)
    unusual_expense = Expense(
        user_id=test_user.id,
        merchant="24/7 Store",
        amount=Decimal("50.00"),
        expense_date=date.today(),
        category="Food",
        time_of_day=time(3, 0, 0)
    )
    db_session.add(unusual_expense)
    db_session.commit()
    db_session.refresh(unusual_expense)
    
    # Detect anomalies
    anomalies = detect_anomalies(db_session, unusual_expense, test_user.id)
    
    # Should detect time-based anomaly
    time_anomalies = [a for a in anomalies if a.anomaly_type == "time-based"]
    assert len(time_anomalies) == 1
    assert time_anomalies[0].severity == "medium"
    assert "unusual" in time_anomalies[0].reason.lower() or "typical" in time_anomalies[0].reason.lower()


def test_time_based_no_anomaly_typical_hours(db_session: Session, test_user: User):
    """Test that no time-based anomaly is detected for typical hours"""
    # Create historical expenses including early morning
    for hour in [3, 4, 5, 9, 12]:
        expense = Expense(
            user_id=test_user.id,
            merchant="Store",
            amount=Decimal("50.00"),
            expense_date=date.today() - timedelta(days=1),
            category="Food",
            time_of_day=time(hour, 0, 0)
        )
        db_session.add(expense)
    db_session.commit()
    
    # Create expense at 3 AM (now typical for this user)
    new_expense = Expense(
        user_id=test_user.id,
        merchant="Store",
        amount=Decimal("50.00"),
        expense_date=date.today(),
        category="Food",
        time_of_day=time(3, 0, 0)
    )
    db_session.add(new_expense)
    db_session.commit()
    db_session.refresh(new_expense)
    
    # Detect anomalies
    anomalies = detect_anomalies(db_session, new_expense, test_user.id)
    
    # Should NOT detect time-based anomaly
    time_anomalies = [a for a in anomalies if a.anomaly_type == "time-based"]
    assert len(time_anomalies) == 0


def test_merchant_based_anomaly_new_merchant(db_session: Session, test_user: User):
    """Test merchant-based anomaly detection for new merchants"""
    # Create historical expenses with known merchants
    for i in range(3):
        expense = Expense(
            user_id=test_user.id,
            merchant="Regular Store",
            amount=Decimal("50.00"),
            expense_date=date.today() - timedelta(days=i+1),
            category="Food"
        )
        db_session.add(expense)
    db_session.commit()
    
    # Create expense with new merchant
    new_expense = Expense(
        user_id=test_user.id,
        merchant="Brand New Store",
        amount=Decimal("50.00"),
        expense_date=date.today(),
        category="Food"
    )
    db_session.add(new_expense)
    db_session.commit()
    db_session.refresh(new_expense)
    
    # Detect anomalies
    anomalies = detect_anomalies(db_session, new_expense, test_user.id)
    
    # Should detect merchant-based anomaly
    merchant_anomalies = [a for a in anomalies if a.anomaly_type == "merchant-based"]
    assert len(merchant_anomalies) == 1
    assert merchant_anomalies[0].severity == "low"
    assert "new merchant" in merchant_anomalies[0].reason.lower()


def test_merchant_based_no_anomaly_known_merchant(db_session: Session, test_user: User):
    """Test that no merchant-based anomaly is detected for known merchants"""
    # Create historical expense with merchant
    old_expense = Expense(
        user_id=test_user.id,
        merchant="Regular Store",
        amount=Decimal("50.00"),
        expense_date=date.today() - timedelta(days=30),
        category="Food"
    )
    db_session.add(old_expense)
    db_session.commit()
    
    # Create new expense with same merchant
    new_expense = Expense(
        user_id=test_user.id,
        merchant="Regular Store",
        amount=Decimal("50.00"),
        expense_date=date.today(),
        category="Food"
    )
    db_session.add(new_expense)
    db_session.commit()
    db_session.refresh(new_expense)
    
    # Detect anomalies
    anomalies = detect_anomalies(db_session, new_expense, test_user.id)
    
    # Should NOT detect merchant-based anomaly
    merchant_anomalies = [a for a in anomalies if a.anomaly_type == "merchant-based"]
    assert len(merchant_anomalies) == 0


def test_merchant_based_anomaly_90_day_window(db_session: Session, test_user: User):
    """Test that merchant-based detection uses 90-day window"""
    # Create expense with merchant 91 days ago
    old_expense = Expense(
        user_id=test_user.id,
        merchant="Old Store",
        amount=Decimal("50.00"),
        expense_date=date.today() - timedelta(days=91),
        category="Food"
    )
    db_session.add(old_expense)
    db_session.commit()
    
    # Create new expense with same merchant (should be flagged as new)
    new_expense = Expense(
        user_id=test_user.id,
        merchant="Old Store",
        amount=Decimal("50.00"),
        expense_date=date.today(),
        category="Food"
    )
    db_session.add(new_expense)
    db_session.commit()
    db_session.refresh(new_expense)
    
    # Detect anomalies
    anomalies = detect_anomalies(db_session, new_expense, test_user.id)
    
    # Should detect merchant-based anomaly (merchant not seen in last 90 days)
    merchant_anomalies = [a for a in anomalies if a.anomaly_type == "merchant-based"]
    assert len(merchant_anomalies) == 1


def test_multiple_anomalies_detected(db_session: Session, test_user: User):
    """Test that multiple anomaly types can be detected for one expense"""
    # Create baseline expenses
    for i in range(5):
        expense = Expense(
            user_id=test_user.id,
            merchant="Regular Store",
            amount=Decimal("50.00"),
            expense_date=date.today() - timedelta(days=i+1),
            category="Food",
            time_of_day=time(12, 0, 0)
        )
        db_session.add(expense)
    db_session.commit()
    
    # Create expense with multiple anomalies:
    # - High amount (amount-based)
    # - Unusual time (time-based)
    # - New merchant (merchant-based)
    anomalous_expense = Expense(
        user_id=test_user.id,
        merchant="New Expensive Store",
        amount=Decimal("200.00"),  # 4x average
        expense_date=date.today(),
        category="Food",
        time_of_day=time(3, 0, 0)  # Unusual hour
    )
    db_session.add(anomalous_expense)
    db_session.commit()
    db_session.refresh(anomalous_expense)
    
    # Detect anomalies
    anomalies = detect_anomalies(db_session, anomalous_expense, test_user.id)
    
    # Should detect all three types
    assert len(anomalies) == 3
    anomaly_types = {a.anomaly_type for a in anomalies}
    assert anomaly_types == {"amount-based", "time-based", "merchant-based"}
    assert anomalous_expense.is_anomalous is True


def test_no_anomalies_normal_expense(db_session: Session, test_user: User):
    """Test that no anomalies are detected for normal expenses"""
    # Create baseline expenses
    for i in range(5):
        expense = Expense(
            user_id=test_user.id,
            merchant="Regular Store",
            amount=Decimal("50.00"),
            expense_date=date.today() - timedelta(days=i+1),
            category="Food",
            time_of_day=time(12, 0, 0)
        )
        db_session.add(expense)
    db_session.commit()
    
    # Create normal expense
    normal_expense = Expense(
        user_id=test_user.id,
        merchant="Regular Store",
        amount=Decimal("50.00"),
        expense_date=date.today(),
        category="Food",
        time_of_day=time(12, 0, 0)
    )
    db_session.add(normal_expense)
    db_session.commit()
    db_session.refresh(normal_expense)
    
    # Detect anomalies
    anomalies = detect_anomalies(db_session, normal_expense, test_user.id)
    
    # Should detect no anomalies
    assert len(anomalies) == 0
    assert normal_expense.is_anomalous is False


def test_skip_expense_without_amount(db_session: Session, test_user: User):
    """Test that expenses without amount are skipped"""
    expense = Expense(
        user_id=test_user.id,
        merchant="Store",
        amount=None,
        expense_date=date.today(),
        category="Food"
    )
    db_session.add(expense)
    db_session.commit()
    db_session.refresh(expense)
    
    # Detect anomalies
    anomalies = detect_anomalies(db_session, expense, test_user.id)
    
    # Should return empty list
    assert len(anomalies) == 0
