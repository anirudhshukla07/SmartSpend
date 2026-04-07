"""
Tests for expense service with enhanced fields.

Requirements: 1.7, 1.8, 8.1, 8.2, 8.3, 8.4, 8.5
"""

import pytest
from datetime import date, time
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import Expense, User
from app.services.expense_service import create_expense, create_expense_from_data


# Create in-memory SQLite database for testing
@pytest.fixture
def db_session():
    """Create a test database session"""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    
    # Create a test user
    user = User(
        name="Test User",
        email="test@example.com",
        password_hash="hashed_password"
    )
    session.add(user)
    session.commit()
    
    yield session
    session.close()


class TestExpenseService:
    """Test suite for expense service"""
    
    def test_create_expense_with_all_fields(self, db_session):
        """Test creating expense with all enhanced fields"""
        expense_data = {
            "merchant": "Starbucks",
            "amount": 15.50,
            "expense_date": "2024-01-15",
            "category": "Food",
            "payment_mode": "card",
            "tax_amount": 1.50,
            "subtotal": 14.00,
            "line_items": [
                {"name": "Coffee", "quantity": 1, "price": 15.50}
            ],
            "time_of_day": "14:30:00",
            "confidence_score": 0.95
        }
        
        user = db_session.query(User).first()
        expense = create_expense(
            db=db_session,
            expense_data=expense_data,
            raw_text="STARBUCKS receipt text",
            file_path="/uploads/receipt.jpg",
            user_id=user.id
        )
        
        assert expense.id is not None
        assert expense.user_id == user.id
        assert expense.merchant == "Starbucks"
        assert float(expense.amount) == 15.50
        assert expense.category == "Food"
        assert expense.payment_mode == "card"
        assert float(expense.tax_amount) == 1.50
        assert float(expense.subtotal) == 14.00
        assert expense.items_json is not None
        assert '"Coffee"' in expense.items_json
        assert expense.time_of_day == time(14, 30, 0)
        assert float(expense.confidence_score) == 0.95
        assert expense.is_anomalous is False
    
    def test_create_expense_with_minimal_fields(self, db_session):
        """Test creating expense with minimal fields"""
        expense_data = {
            "merchant": "Store",
            "amount": 10.00,
            "confidence_score": 0.45
        }
        
        expense = create_expense(
            db=db_session,
            expense_data=expense_data,
            raw_text="Store receipt",
            file_path="/uploads/receipt2.jpg"
        )
        
        assert expense.id is not None
        assert expense.merchant == "Store"
        assert float(expense.amount) == 10.00
        assert expense.category is None
        assert expense.payment_mode is None
        assert expense.tax_amount is None
        assert expense.subtotal is None
        assert expense.items_json is None
        assert expense.time_of_day is None
        assert float(expense.confidence_score) == 0.45
    
    def test_create_expense_from_data_manual_entry(self, db_session):
        """Test creating expense from manual entry (not receipt)"""
        expense_data = {
            "merchant": "Manual Store",
            "amount": 25.00,
            "expense_date": date(2024, 1, 20),
            "category": "Shopping",
            "payment_mode": "cash",
            "tax_amount": 2.00,
            "subtotal": 23.00
        }
        
        user = db_session.query(User).first()
        expense = create_expense_from_data(
            db=db_session,
            expense_data=expense_data,
            user_id=user.id
        )
        
        assert expense.id is not None
        assert expense.user_id == user.id
        assert expense.merchant == "Manual Store"
        assert float(expense.amount) == 25.00
        assert expense.category == "Shopping"
        assert expense.payment_mode == "cash"
        assert float(expense.tax_amount) == 2.00
        assert float(expense.subtotal) == 23.00
        assert float(expense.confidence_score) == 1.0  # Manual entry defaults to 1.0
    
    def test_create_expense_with_items_json_string(self, db_session):
        """Test creating expense with items_json as string"""
        expense_data = {
            "merchant": "Store",
            "amount": 30.00,
            "items_json": '[{"name": "Item1", "price": 15.00}, {"name": "Item2", "price": 15.00}]',
            "confidence_score": 0.8
        }
        
        user = db_session.query(User).first()
        expense = create_expense_from_data(
            db=db_session,
            expense_data=expense_data,
            user_id=user.id
        )
        
        assert expense.items_json is not None
        assert '"Item1"' in expense.items_json
        assert '"Item2"' in expense.items_json
    
    def test_create_expense_low_confidence(self, db_session):
        """Test creating expense with low confidence score"""
        expense_data = {
            "merchant": "Unknown",
            "amount": 5.00,
            "confidence_score": 0.3  # Low confidence
        }
        
        expense = create_expense(
            db=db_session,
            expense_data=expense_data,
            raw_text="Unclear receipt",
            file_path="/uploads/receipt3.jpg"
        )
        
        assert expense.id is not None
        assert float(expense.confidence_score) == 0.3
        # This should trigger needs_review flag in the response
        assert expense.confidence_score < 0.7
    
    def test_create_expense_with_payment_modes(self, db_session):
        """Test creating expenses with different payment modes"""
        payment_modes = ["cash", "card", "UPI", "wallet", "other"]
        
        for mode in payment_modes:
            expense_data = {
                "merchant": f"Store {mode}",
                "amount": 10.00,
                "payment_mode": mode,
                "confidence_score": 0.8
            }
            
            expense = create_expense(
                db=db_session,
                expense_data=expense_data,
                raw_text=f"Receipt with {mode}",
                file_path=f"/uploads/{mode}.jpg"
            )
            
            assert expense.payment_mode == mode


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
