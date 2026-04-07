"""
Tests for User model
"""
import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import User, Base
from app.auth import hash_password


# Create in-memory SQLite database for testing
TEST_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def db():
    """Create test database and session"""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    yield db
    db.close()
    Base.metadata.drop_all(bind=engine)


def test_user_model_has_required_fields(db):
    """Test that User model has all required fields"""
    user = User(
        name="Test User",
        email="test@example.com",
        password_hash=hash_password("password123")
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    assert user.id is not None
    assert user.name == "Test User"
    assert user.email == "test@example.com"
    assert user.password_hash is not None
    assert user.created_at is not None
    assert hasattr(user, 'last_login')


def test_user_model_last_login_nullable(db):
    """Test that last_login field is nullable"""
    user = User(
        name="Test User",
        email="test@example.com",
        password_hash=hash_password("password123")
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # last_login should be None initially
    assert user.last_login is None


def test_user_model_last_login_can_be_set(db):
    """Test that last_login field can be set"""
    user = User(
        name="Test User",
        email="test@example.com",
        password_hash=hash_password("password123")
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Set last_login
    now = datetime.now()
    user.last_login = now
    db.commit()
    db.refresh(user)
    
    assert user.last_login is not None
    # Compare timestamps (allowing small difference due to precision)
    assert abs((user.last_login - now).total_seconds()) < 1


def test_user_model_password_hash_uses_bcrypt(db):
    """Test that password_hash stores bcrypt hashes"""
    password = "TestPassword123"
    user = User(
        name="Test User",
        email="test@example.com",
        password_hash=hash_password(password)
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Bcrypt hashes start with $2b$12$ (cost factor 12)
    assert user.password_hash.startswith("$2b$12$")
    assert len(user.password_hash) == 60


def test_user_model_created_at_auto_set(db):
    """Test that created_at is automatically set"""
    user = User(
        name="Test User",
        email="test@example.com",
        password_hash=hash_password("password123")
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # created_at should be set automatically
    assert user.created_at is not None
