"""
Unit tests for the extended Expense model
Tests the new fields added for AI Financial Coach features
"""

import pytest
from datetime import date, time, datetime
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Expense, User


# Use in-memory SQLite for testing
TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture
def db_session():
    """Create a test database session"""
    engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(bind=engine)
    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestSessionLocal()
    
    yield session
    
    session.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_user(db_session):
    """Create a test user"""
    user = User(
        name="Test User",
        email="test@example.com",
        password_hash="hashed_password"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_expense_model_has_new_fields(db_session, test_user):
    """Test that Expense model has all new fields"""
    expense = Expense(
        user_id=test_user.id,
        merchant="Test Store",
        amount=Decimal("100.50"),
        expense_date=date(2024, 1, 15),
        category="Food",
        payment_mode="card",
        tax_amount=Decimal("10.05"),
        subtotal=Decimal("90.45"),
        items_json='[{"item": "Coffee", "price": 5.00}]',
        is_anomalous=False,
        time_of_day=time(14, 30, 0),
        confidence_score=Decimal("0.95")
    )
    
    db_session.add(expense)
    db_session.commit()
    db_session.refresh(expense)
    
    # Verify all fields are saved correctly
    assert expense.id is not None
    assert expense.user_id == test_user.id
    assert expense.merchant == "Test Store"
    assert expense.amount == Decimal("100.50")
    assert expense.payment_mode == "card"
    assert expense.tax_amount == Decimal("10.05")
    assert expense.subtotal == Decimal("90.45")
    assert expense.items_json == '[{"item": "Coffee", "price": 5.00}]'
    assert expense.is_anomalous is False
    assert expense.time_of_day == time(14, 30, 0)
    assert expense.confidence_score == Decimal("0.95")


def test_expense_model_nullable_fields(db_session):
    """Test that new fields can be null (backward compatibility)"""
    expense = Expense(
        merchant="Test Store",
        amount=Decimal("50.00"),
        expense_date=date(2024, 1, 15),
        category="Shopping"
    )
    
    db_session.add(expense)
    db_session.commit()
    db_session.refresh(expense)
    
    # Verify nullable fields are None
    assert expense.user_id is None
    assert expense.payment_mode is None
    assert expense.tax_amount is None
    assert expense.subtotal is None
    assert expense.items_json is None
    assert expense.is_anomalous is False  # Default value
    assert expense.time_of_day is None


def test_expense_payment_modes(db_session, test_user):
    """Test different payment modes"""
    payment_modes = ["cash", "card", "UPI", "wallet", "other"]
    
    for mode in payment_modes:
        expense = Expense(
            user_id=test_user.id,
            merchant=f"Store {mode}",
            amount=Decimal("25.00"),
            expense_date=date(2024, 1, 15),
            category="Food",
            payment_mode=mode
        )
        db_session.add(expense)
    
    db_session.commit()
    
    # Verify all payment modes are saved
    expenses = db_session.query(Expense).filter(Expense.user_id == test_user.id).all()
    assert len(expenses) == len(payment_modes)
    
    saved_modes = [e.payment_mode for e in expenses]
    for mode in payment_modes:
        assert mode in saved_modes


def test_expense_anomalous_flag(db_session, test_user):
    """Test anomalous flag functionality"""
    normal_expense = Expense(
        user_id=test_user.id,
        merchant="Regular Store",
        amount=Decimal("20.00"),
        expense_date=date(2024, 1, 15),
        category="Food",
        is_anomalous=False
    )
    
    anomalous_expense = Expense(
        user_id=test_user.id,
        merchant="Unusual Store",
        amount=Decimal("500.00"),
        expense_date=date(2024, 1, 15),
        category="Food",
        is_anomalous=True
    )
    
    db_session.add(normal_expense)
    db_session.add(anomalous_expense)
    db_session.commit()
    
    # Query anomalous expenses
    anomalies = db_session.query(Expense).filter(
        Expense.user_id == test_user.id,
        Expense.is_anomalous == True
    ).all()
    
    assert len(anomalies) == 1
    assert anomalies[0].amount == Decimal("500.00")


def test_expense_user_relationship(db_session, test_user):
    """Test foreign key relationship with User"""
    expense = Expense(
        user_id=test_user.id,
        merchant="Test Store",
        amount=Decimal("30.00"),
        expense_date=date(2024, 1, 15),
        category="Transport"
    )
    
    db_session.add(expense)
    db_session.commit()
    
    # Verify the expense is linked to the user
    saved_expense = db_session.query(Expense).filter(Expense.user_id == test_user.id).first()
    assert saved_expense is not None
    assert saved_expense.user_id == test_user.id


def test_expense_items_json_storage(db_session, test_user):
    """Test storing line items as JSON"""
    items_data = '[{"item": "Coffee", "price": 5.00, "quantity": 2}, {"item": "Muffin", "price": 3.50, "quantity": 1}]'
    
    expense = Expense(
        user_id=test_user.id,
        merchant="Cafe",
        amount=Decimal("13.50"),
        expense_date=date(2024, 1, 15),
        category="Food",
        items_json=items_data,
        subtotal=Decimal("13.50"),
        tax_amount=Decimal("0.00")
    )
    
    db_session.add(expense)
    db_session.commit()
    db_session.refresh(expense)
    
    # Verify JSON is stored correctly
    assert expense.items_json == items_data
    
    # Verify we can parse it back
    import json
    items = json.loads(expense.items_json)
    assert len(items) == 2
    assert items[0]["item"] == "Coffee"
    assert items[1]["item"] == "Muffin"


def test_expense_time_of_day_storage(db_session, test_user):
    """Test storing time of day"""
    morning_time = time(8, 30, 0)
    evening_time = time(19, 45, 30)
    
    morning_expense = Expense(
        user_id=test_user.id,
        merchant="Coffee Shop",
        amount=Decimal("5.00"),
        expense_date=date(2024, 1, 15),
        category="Food",
        time_of_day=morning_time
    )
    
    evening_expense = Expense(
        user_id=test_user.id,
        merchant="Restaurant",
        amount=Decimal("45.00"),
        expense_date=date(2024, 1, 15),
        category="Food",
        time_of_day=evening_time
    )
    
    db_session.add(morning_expense)
    db_session.add(evening_expense)
    db_session.commit()
    
    # Query expenses by time
    expenses = db_session.query(Expense).filter(Expense.user_id == test_user.id).all()
    assert len(expenses) == 2
    
    times = [e.time_of_day for e in expenses]
    assert morning_time in times
    assert evening_time in times
