"""
Tests for user data isolation (Requirements 13.3, 13.4)

Ensures that all queries filter by user_id and users can only access their own data.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import date

from app.main import app
from app.models import User, Expense, Budget, Anomaly
from app.auth import hash_password, create_session_token
from app.database import Base, engine, get_db
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Create test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_isolation.db"
test_engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database for each test"""
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def test_users(db_session):
    """Create two test users"""
    user1 = User(
        name="User One",
        email="user1@test.com",
        password_hash=hash_password("password123")
    )
    user2 = User(
        name="User Two",
        email="user2@test.com",
        password_hash=hash_password("password123")
    )
    
    db_session.add(user1)
    db_session.add(user2)
    db_session.commit()
    db_session.refresh(user1)
    db_session.refresh(user2)
    
    return user1, user2


@pytest.fixture
def auth_tokens(db_session, test_users):
    """Create authentication tokens for both users"""
    from app.models import UserSession
    
    user1, user2 = test_users
    
    token1 = create_session_token()
    token2 = create_session_token()
    
    session1 = UserSession(user_id=user1.id, session_token=token1)
    session2 = UserSession(user_id=user2.id, session_token=token2)
    
    db_session.add(session1)
    db_session.add(session2)
    db_session.commit()
    
    return token1, token2


@pytest.fixture
def sample_expenses(db_session, test_users):
    """Create sample expenses for both users"""
    user1, user2 = test_users
    
    # User 1 expenses
    expense1_1 = Expense(
        user_id=user1.id,
        merchant="Store A",
        amount=100.00,
        expense_date=date(2024, 1, 15),
        category="Food"
    )
    expense1_2 = Expense(
        user_id=user1.id,
        merchant="Store B",
        amount=50.00,
        expense_date=date(2024, 1, 16),
        category="Transport"
    )
    
    # User 2 expenses
    expense2_1 = Expense(
        user_id=user2.id,
        merchant="Store C",
        amount=200.00,
        expense_date=date(2024, 1, 15),
        category="Shopping"
    )
    expense2_2 = Expense(
        user_id=user2.id,
        merchant="Store D",
        amount=75.00,
        expense_date=date(2024, 1, 16),
        category="Entertainment"
    )
    
    db_session.add_all([expense1_1, expense1_2, expense2_1, expense2_2])
    db_session.commit()
    
    return {
        "user1": [expense1_1, expense1_2],
        "user2": [expense2_1, expense2_2]
    }


def override_get_db():
    """Override database dependency for testing"""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


class TestUserDataIsolation:
    """Test suite for user data isolation"""
    
    def test_list_expenses_only_returns_user_expenses(self, db_session, test_users, auth_tokens, sample_expenses):
        """
        Test that GET /expenses only returns expenses for the authenticated user.
        Requirements: 13.3, 13.4
        """
        app.dependency_overrides[get_db] = override_get_db
        client = TestClient(app)
        
        token1, token2 = auth_tokens
        user1, user2 = test_users
        
        # User 1 should only see their expenses
        response1 = client.get("/expenses/", headers={"Authorization": f"Bearer {token1}"})
        assert response1.status_code == 200
        expenses1 = response1.json()
        assert len(expenses1) == 2
        for expense in expenses1:
            # Verify all expenses belong to user1
            db_expense = db_session.query(Expense).filter(Expense.id == expense["id"]).first()
            assert db_expense.user_id == user1.id
        
        # User 2 should only see their expenses
        response2 = client.get("/expenses/", headers={"Authorization": f"Bearer {token2}"})
        assert response2.status_code == 200
        expenses2 = response2.json()
        assert len(expenses2) == 2
        for expense in expenses2:
            # Verify all expenses belong to user2
            db_expense = db_session.query(Expense).filter(Expense.id == expense["id"]).first()
            assert db_expense.user_id == user2.id
        
        app.dependency_overrides.clear()
    
    def test_get_expense_by_id_enforces_user_isolation(self, db_session, test_users, auth_tokens, sample_expenses):
        """
        Test that GET /expenses/{id} only returns expense if it belongs to the authenticated user.
        Requirements: 13.3, 13.4
        """
        app.dependency_overrides[get_db] = override_get_db
        client = TestClient(app)
        
        token1, token2 = auth_tokens
        user1_expenses = sample_expenses["user1"]
        user2_expenses = sample_expenses["user2"]
        
        # User 1 can access their own expense
        response = client.get(f"/expenses/{user1_expenses[0].id}", headers={"Authorization": f"Bearer {token1}"})
        assert response.status_code == 200
        
        # User 1 cannot access User 2's expense
        response = client.get(f"/expenses/{user2_expenses[0].id}", headers={"Authorization": f"Bearer {token1}"})
        assert response.status_code == 404
        
        # User 2 can access their own expense
        response = client.get(f"/expenses/{user2_expenses[0].id}", headers={"Authorization": f"Bearer {token2}"})
        assert response.status_code == 200
        
        # User 2 cannot access User 1's expense
        response = client.get(f"/expenses/{user1_expenses[0].id}", headers={"Authorization": f"Bearer {token2}"})
        assert response.status_code == 404
        
        app.dependency_overrides.clear()
    
    def test_delete_expense_enforces_user_isolation(self, db_session, test_users, auth_tokens, sample_expenses):
        """
        Test that DELETE /expenses/{id} only deletes expense if it belongs to the authenticated user.
        Requirements: 13.3, 13.4
        """
        app.dependency_overrides[get_db] = override_get_db
        client = TestClient(app)
        
        token1, token2 = auth_tokens
        user1_expenses = sample_expenses["user1"]
        user2_expenses = sample_expenses["user2"]
        
        # User 1 cannot delete User 2's expense
        response = client.delete(f"/expenses/{user2_expenses[0].id}", headers={"Authorization": f"Bearer {token1}"})
        assert response.status_code == 404
        
        # Verify expense still exists
        expense = db_session.query(Expense).filter(Expense.id == user2_expenses[0].id).first()
        assert expense is not None
        
        # User 1 can delete their own expense
        response = client.delete(f"/expenses/{user1_expenses[0].id}", headers={"Authorization": f"Bearer {token1}"})
        assert response.status_code == 200
        
        # Verify expense is deleted
        expense = db_session.query(Expense).filter(Expense.id == user1_expenses[0].id).first()
        assert expense is None
        
        app.dependency_overrides.clear()
    
    def test_analytics_endpoints_filter_by_user(self, db_session, test_users, auth_tokens, sample_expenses):
        """
        Test that analytics endpoints only return data for the authenticated user.
        Requirements: 13.3, 13.4
        """
        app.dependency_overrides[get_db] = override_get_db
        client = TestClient(app)
        
        token1, token2 = auth_tokens
        
        # User 1 total spending
        response1 = client.get("/analytics/total-spending", headers={"Authorization": f"Bearer {token1}"})
        assert response1.status_code == 200
        total1 = response1.json()["total_spending"]
        assert total1 == 150.00  # 100 + 50
        
        # User 2 total spending
        response2 = client.get("/analytics/total-spending", headers={"Authorization": f"Bearer {token2}"})
        assert response2.status_code == 200
        total2 = response2.json()["total_spending"]
        assert total2 == 275.00  # 200 + 75
        
        app.dependency_overrides.clear()
    
    def test_unauthenticated_requests_are_rejected(self, db_session, sample_expenses):
        """
        Test that requests without authentication are rejected.
        Requirements: 13.3, 13.4
        """
        app.dependency_overrides[get_db] = override_get_db
        client = TestClient(app)
        
        # No auth header
        response = client.get("/expenses/")
        assert response.status_code == 401
        
        # Invalid token
        response = client.get("/expenses/", headers={"Authorization": "Bearer invalid_token"})
        assert response.status_code == 401
        
        app.dependency_overrides.clear()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
