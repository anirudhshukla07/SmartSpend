"""
Unit tests for Anomaly model
"""

import pytest
from datetime import date, time
from decimal import Decimal
from sqlalchemy.orm import Session
from app.models import Anomaly, Expense, User
from app.database import SessionLocal


@pytest.fixture
def db_session():
    """Create a database session for testing"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def test_user(db_session: Session):
    """Create a test user"""
    user = User(
        name="Test User",
        email=f"test_anomaly_{id(db_session)}@example.com",
        password_hash="hashed_password"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def test_expense(db_session: Session, test_user: User):
    """Create a test expense"""
    expense = Expense(
        user_id=test_user.id,
        merchant="Test Merchant",
        amount=Decimal("150.00"),
        expense_date=date.today(),
        category="Shopping",
        payment_mode="card",
        is_anomalous=True
    )
    db_session.add(expense)
    db_session.commit()
    db_session.refresh(expense)
    return expense


def test_create_anomaly(db_session: Session, test_expense: Expense):
    """Test creating an anomaly record"""
    anomaly = Anomaly(
        expense_id=test_expense.id,
        anomaly_type="amount-based",
        severity="high",
        reason="Amount exceeds 2x category average",
        is_dismissed=False,
        is_acknowledged=False
    )
    
    db_session.add(anomaly)
    db_session.commit()
    db_session.refresh(anomaly)
    
    assert anomaly.id is not None
    assert anomaly.expense_id == test_expense.id
    assert anomaly.anomaly_type == "amount-based"
    assert anomaly.severity == "high"
    assert anomaly.reason == "Amount exceeds 2x category average"
    assert anomaly.is_dismissed is False
    assert anomaly.is_acknowledged is False
    assert anomaly.created_at is not None


def test_anomaly_types(db_session: Session, test_expense: Expense):
    """Test different anomaly types"""
    anomaly_types = ["amount-based", "time-based", "merchant-based"]
    
    for anomaly_type in anomaly_types:
        anomaly = Anomaly(
            expense_id=test_expense.id,
            anomaly_type=anomaly_type,
            severity="medium",
            reason=f"Test {anomaly_type} anomaly"
        )
        db_session.add(anomaly)
    
    db_session.commit()
    
    anomalies = db_session.query(Anomaly).filter(
        Anomaly.expense_id == test_expense.id
    ).all()
    
    assert len(anomalies) == 3
    assert set(a.anomaly_type for a in anomalies) == set(anomaly_types)


def test_anomaly_severity_levels(db_session: Session, test_expense: Expense):
    """Test different severity levels"""
    severity_levels = ["low", "medium", "high"]
    
    for severity in severity_levels:
        anomaly = Anomaly(
            expense_id=test_expense.id,
            anomaly_type="amount-based",
            severity=severity,
            reason=f"Test {severity} severity"
        )
        db_session.add(anomaly)
    
    db_session.commit()
    
    anomalies = db_session.query(Anomaly).filter(
        Anomaly.expense_id == test_expense.id
    ).all()
    
    assert len(anomalies) == 3
    assert set(a.severity for a in anomalies) == set(severity_levels)


def test_acknowledge_anomaly(db_session: Session, test_expense: Expense):
    """Test acknowledging an anomaly"""
    anomaly = Anomaly(
        expense_id=test_expense.id,
        anomaly_type="merchant-based",
        severity="low",
        reason="New merchant detected"
    )
    
    db_session.add(anomaly)
    db_session.commit()
    
    # Acknowledge the anomaly
    anomaly.is_acknowledged = True
    db_session.commit()
    db_session.refresh(anomaly)
    
    assert anomaly.is_acknowledged is True
    assert anomaly.is_dismissed is False


def test_dismiss_anomaly(db_session: Session, test_expense: Expense):
    """Test dismissing an anomaly"""
    anomaly = Anomaly(
        expense_id=test_expense.id,
        anomaly_type="time-based",
        severity="low",
        reason="Unusual purchase time"
    )
    
    db_session.add(anomaly)
    db_session.commit()
    
    # Dismiss the anomaly
    anomaly.is_dismissed = True
    db_session.commit()
    db_session.refresh(anomaly)
    
    assert anomaly.is_dismissed is True
    assert anomaly.is_acknowledged is False


def test_filter_dismissed_anomalies(db_session: Session, test_expense: Expense):
    """Test filtering out dismissed anomalies"""
    # Create multiple anomalies
    anomaly1 = Anomaly(
        expense_id=test_expense.id,
        anomaly_type="amount-based",
        severity="high",
        reason="High amount",
        is_dismissed=False
    )
    
    anomaly2 = Anomaly(
        expense_id=test_expense.id,
        anomaly_type="time-based",
        severity="low",
        reason="Unusual time",
        is_dismissed=True
    )
    
    db_session.add_all([anomaly1, anomaly2])
    db_session.commit()
    
    # Query non-dismissed anomalies
    active_anomalies = db_session.query(Anomaly).filter(
        Anomaly.expense_id == test_expense.id,
        Anomaly.is_dismissed == False
    ).all()
    
    assert len(active_anomalies) == 1
    assert active_anomalies[0].anomaly_type == "amount-based"


def test_cascade_delete_expense(db_session: Session, test_expense: Expense):
    """Test that anomalies are deleted when expense is deleted"""
    # Create anomaly
    anomaly = Anomaly(
        expense_id=test_expense.id,
        anomaly_type="amount-based",
        severity="high",
        reason="Test cascade delete"
    )
    
    db_session.add(anomaly)
    db_session.commit()
    
    anomaly_id = anomaly.id
    expense_id = test_expense.id
    
    # Delete the expense
    db_session.delete(test_expense)
    db_session.commit()
    
    # Verify anomaly is also deleted
    deleted_anomaly = db_session.query(Anomaly).filter(
        Anomaly.id == anomaly_id
    ).first()
    
    assert deleted_anomaly is None
