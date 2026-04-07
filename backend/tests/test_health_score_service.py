"""
Unit tests for Health Score Service

Tests each component calculation and total score calculation.
Requirements: 5.2, 5.3, 5.4, 5.5, 5.6
"""

import pytest
from datetime import date, timedelta, time
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import User, Expense, Budget, Anomaly, HealthScore
from app.services.health_score_service import HealthScoreService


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
        email="test_health@example.com",
        password_hash="hashed_password"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


class TestHealthScoreService:
    """Test suite for HealthScoreService"""
    
    def test_calculate_health_score_structure(self, db_session, test_user):
        """Test that calculate_health_score returns correct structure
        
        Requirements: 5.1
        """
        service = HealthScoreService(db_session)
        result = service.calculate_health_score(test_user.id)
        
        # Verify structure
        assert "total_score" in result
        assert "budget_adherence_score" in result
        assert "category_balance_score" in result
        assert "spending_stability_score" in result
        assert "savings_potential_score" in result
        assert "anomaly_control_score" in result
        assert "score_date" in result
        
        # Verify score is between 0 and 100
        assert 0 <= result["total_score"] <= 100
    
    def test_budget_adherence_no_budgets(self, db_session, test_user):
        """Test budget adherence with no budgets returns neutral score
        
        Requirements: 5.2
        """
        service = HealthScoreService(db_session)
        score = service._calculate_budget_adherence(test_user.id)
        
        # Should return neutral score (12.5 out of 25)
        assert score == 12.5
    
    def test_budget_adherence_all_within_budget(self, db_session, test_user):
        """Test budget adherence when all budgets are within limits
        
        Requirements: 5.2
        """
        # Create budgets all within limits
        budgets = [
            Budget(user_id=test_user.id, category="Food", 
                   monthly_limit=Decimal("500.00"), used_amount=Decimal("400.00"),
                   start_date=date.today()),
            Budget(user_id=test_user.id, category="Transport",
                   monthly_limit=Decimal("200.00"), used_amount=Decimal("150.00"),
                   start_date=date.today())
        ]
        for budget in budgets:
            db_session.add(budget)
        db_session.commit()
        
        service = HealthScoreService(db_session)
        score = service._calculate_budget_adherence(test_user.id)
        
        # All budgets within limits = 25 points
        assert score == 25.0
    
    def test_budget_adherence_some_exceeded(self, db_session, test_user):
        """Test budget adherence when some budgets are exceeded
        
        Requirements: 5.2
        """
        # Create budgets with one exceeded
        budgets = [
            Budget(user_id=test_user.id, category="Food",
                   monthly_limit=Decimal("500.00"), used_amount=Decimal("400.00"),
                   start_date=date.today()),
            Budget(user_id=test_user.id, category="Transport",
                   monthly_limit=Decimal("200.00"), used_amount=Decimal("250.00"),  # Exceeded
                   start_date=date.today())
        ]
        for budget in budgets:
            db_session.add(budget)
        db_session.commit()
        
        service = HealthScoreService(db_session)
        score = service._calculate_budget_adherence(test_user.id)
        
        # 1 out of 2 budgets within limits = 12.5 points
        assert score == 12.5
    
    def test_category_balance_insufficient_categories(self, db_session, test_user):
        """Test category balance with insufficient categories
        
        Requirements: 5.3
        """
        # Create expenses in only one category
        today = date.today()
        expense = Expense(
            user_id=test_user.id,
            merchant="Store",
            amount=Decimal("100.00"),
            expense_date=today,
            category="Food"
        )
        db_session.add(expense)
        db_session.commit()
        
        service = HealthScoreService(db_session)
        score = service._calculate_category_balance(test_user.id)
        
        # Not enough categories = neutral score (10.0)
        assert score == 10.0
    
    def test_category_balance_even_distribution(self, db_session, test_user):
        """Test category balance with even distribution
        
        Requirements: 5.3
        """
        today = date.today()
        first_day = date(today.year, today.month, 1)
        
        # Create expenses evenly distributed across categories
        categories = ["Food", "Transport", "Shopping"]
        for category in categories:
            expense = Expense(
                user_id=test_user.id,
                merchant="Store",
                amount=Decimal("100.00"),
                expense_date=first_day,
                category=category
            )
            db_session.add(expense)
        db_session.commit()
        
        service = HealthScoreService(db_session)
        score = service._calculate_category_balance(test_user.id)
        
        # Even distribution = high score (close to 20)
        assert score >= 18.0
    
    def test_category_balance_uneven_distribution(self, db_session, test_user):
        """Test category balance with uneven distribution
        
        Requirements: 5.3
        """
        today = date.today()
        first_day = date(today.year, today.month, 1)
        
        # Create expenses with uneven distribution
        expenses = [
            Expense(user_id=test_user.id, merchant="Store", amount=Decimal("500.00"),
                    expense_date=first_day, category="Food"),
            Expense(user_id=test_user.id, merchant="Store", amount=Decimal("50.00"),
                    expense_date=first_day, category="Transport"),
            Expense(user_id=test_user.id, merchant="Store", amount=Decimal("50.00"),
                    expense_date=first_day, category="Shopping")
        ]
        for expense in expenses:
            db_session.add(expense)
        db_session.commit()
        
        service = HealthScoreService(db_session)
        score = service._calculate_category_balance(test_user.id)
        
        # Uneven distribution = lower score
        assert score < 15.0
    
    def test_spending_stability_insufficient_data(self, db_session, test_user):
        """Test spending stability with insufficient data
        
        Requirements: 5.4
        """
        # Create only 2 expenses (less than 5)
        today = date.today()
        for i in range(2):
            expense = Expense(
                user_id=test_user.id,
                merchant="Store",
                amount=Decimal("50.00"),
                expense_date=today - timedelta(days=i),
                category="Food"
            )
            db_session.add(expense)
        db_session.commit()
        
        service = HealthScoreService(db_session)
        score = service._calculate_spending_stability(test_user.id)
        
        # Not enough data = neutral score (10.0)
        assert score == 10.0
    
    def test_spending_stability_stable_spending(self, db_session, test_user):
        """Test spending stability with stable daily spending
        
        Requirements: 5.4
        """
        today = date.today()
        
        # Create expenses with consistent daily amounts
        for i in range(15):
            expense = Expense(
                user_id=test_user.id,
                merchant="Store",
                amount=Decimal("50.00"),
                expense_date=today - timedelta(days=i),
                category="Food"
            )
            db_session.add(expense)
        db_session.commit()
        
        service = HealthScoreService(db_session)
        score = service._calculate_spending_stability(test_user.id)
        
        # Stable spending = high score (should be above neutral 10.0)
        assert score >= 10.0
    
    def test_spending_stability_volatile_spending(self, db_session, test_user):
        """Test spending stability with volatile daily spending
        
        Requirements: 5.4
        """
        today = date.today()
        
        # Create expenses with highly variable amounts
        amounts = [10, 200, 15, 300, 20, 250, 25, 180, 30, 220]
        for i, amount in enumerate(amounts):
            expense = Expense(
                user_id=test_user.id,
                merchant="Store",
                amount=Decimal(str(amount)),
                expense_date=today - timedelta(days=i),
                category="Food"
            )
            db_session.add(expense)
        db_session.commit()
        
        service = HealthScoreService(db_session)
        score = service._calculate_spending_stability(test_user.id)
        
        # Volatile spending = lower score
        assert score < 15.0
    
    def test_savings_potential_no_prediction(self, db_session, test_user):
        """Test savings potential with no prediction data
        
        Requirements: 5.5
        """
        service = HealthScoreService(db_session)
        score = service._calculate_savings_potential(test_user.id)
        
        # No prediction = neutral score (10.0)
        assert score == 10.0
    
    def test_savings_potential_spending_below_prediction(self, db_session, test_user):
        """Test savings potential when spending below prediction
        
        Requirements: 5.5
        """
        today = date.today()
        first_day = date(today.year, today.month, 1)
        
        # Create minimal expenses (spending well below average)
        for i in range(3):
            expense = Expense(
                user_id=test_user.id,
                merchant="Store",
                amount=Decimal("10.00"),
                expense_date=first_day + timedelta(days=i),
                category="Food"
            )
            db_session.add(expense)
        db_session.commit()
        
        service = HealthScoreService(db_session)
        score = service._calculate_savings_potential(test_user.id)
        
        # Spending below prediction = score around neutral or higher
        assert score >= 9.0
    
    def test_anomaly_control_no_anomalies(self, db_session, test_user):
        """Test anomaly control with no anomalies
        
        Requirements: 5.6
        """
        service = HealthScoreService(db_session)
        score = service._calculate_anomaly_control(test_user.id)
        
        # No anomalies = maximum score (15.0)
        assert score == 15.0
    
    def test_anomaly_control_few_anomalies(self, db_session, test_user):
        """Test anomaly control with few anomalies (1-2)
        
        Requirements: 5.6
        """
        today = date.today()
        
        # Create expenses with anomalies
        for i in range(2):
            expense = Expense(
                user_id=test_user.id,
                merchant="Store",
                amount=Decimal("100.00"),
                expense_date=today - timedelta(days=i),
                category="Food",
                is_anomalous=True
            )
            db_session.add(expense)
            db_session.commit()
            db_session.refresh(expense)
            
            # Create anomaly
            anomaly = Anomaly(
                expense_id=expense.id,
                anomaly_type="amount-based",
                severity="medium",
                reason="Test anomaly",
                is_dismissed=False
            )
            db_session.add(anomaly)
        
        db_session.commit()
        
        service = HealthScoreService(db_session)
        score = service._calculate_anomaly_control(test_user.id)
        
        # 1-2 anomalies = 12 points
        assert score == 12.0
    
    def test_anomaly_control_many_anomalies(self, db_session, test_user):
        """Test anomaly control with many anomalies (10+)
        
        Requirements: 5.6
        """
        today = date.today()
        
        # Create expenses with many anomalies
        for i in range(12):
            expense = Expense(
                user_id=test_user.id,
                merchant="Store",
                amount=Decimal("100.00"),
                expense_date=today - timedelta(days=i),
                category="Food",
                is_anomalous=True
            )
            db_session.add(expense)
            db_session.commit()
            db_session.refresh(expense)
            
            # Create anomaly
            anomaly = Anomaly(
                expense_id=expense.id,
                anomaly_type="amount-based",
                severity="medium",
                reason="Test anomaly",
                is_dismissed=False
            )
            db_session.add(anomaly)
        
        db_session.commit()
        
        service = HealthScoreService(db_session)
        score = service._calculate_anomaly_control(test_user.id)
        
        # 10+ anomalies = 0 points
        assert score == 0.0
    
    def test_store_health_score(self, db_session, test_user):
        """Test storing a health score in the database
        
        Requirements: 5.7
        """
        service = HealthScoreService(db_session)
        
        score_data = {
            "total_score": 75.5,
            "budget_adherence_score": 20.0,
            "category_balance_score": 15.0,
            "spending_stability_score": 18.0,
            "savings_potential_score": 12.5,
            "anomaly_control_score": 10.0,
            "score_date": date.today()
        }
        
        stored_score = service.store_health_score(test_user.id, score_data)
        
        assert stored_score is not None
        assert stored_score.user_id == test_user.id
        assert float(stored_score.total_score) == 75.5
        assert stored_score.score_date == date.today()
    
    def test_get_latest_score(self, db_session, test_user):
        """Test retrieving the latest health score
        
        Requirements: 5.8
        """
        service = HealthScoreService(db_session)
        
        # Store a score
        score_data = {
            "total_score": 80.0,
            "budget_adherence_score": 20.0,
            "category_balance_score": 15.0,
            "spending_stability_score": 18.0,
            "savings_potential_score": 15.0,
            "anomaly_control_score": 12.0,
            "score_date": date.today()
        }
        service.store_health_score(test_user.id, score_data)
        
        # Retrieve latest score
        latest = service.get_latest_score(test_user.id)
        
        assert latest is not None
        assert latest["total_score"] == 80.0
        assert "budget_adherence_score" in latest
    
    def test_get_latest_score_no_scores(self, db_session, test_user):
        """Test retrieving latest score when none exist
        
        Requirements: 5.8
        """
        service = HealthScoreService(db_session)
        latest = service.get_latest_score(test_user.id)
        
        assert latest is None
    
    def test_should_generate_warning_low_score(self, db_session, test_user):
        """Test warning generation for low scores
        
        Requirements: 5.10
        """
        service = HealthScoreService(db_session)
        
        # Score below 50 should generate warning
        assert service.should_generate_warning(45.0) is True
        assert service.should_generate_warning(30.0) is True
    
    def test_should_generate_warning_high_score(self, db_session, test_user):
        """Test no warning for high scores
        
        Requirements: 5.10
        """
        service = HealthScoreService(db_session)
        
        # Score 50 or above should not generate warning
        assert service.should_generate_warning(50.0) is False
        assert service.should_generate_warning(75.0) is False
        assert service.should_generate_warning(100.0) is False
    
    def test_get_score_trends(self, db_session, test_user):
        """Test retrieving score trends over time
        
        Requirements: 5.9
        """
        service = HealthScoreService(db_session)
        
        # Store scores for multiple days
        for i in range(5):
            score_data = {
                "total_score": 70.0 + i,
                "budget_adherence_score": 20.0,
                "category_balance_score": 15.0,
                "spending_stability_score": 18.0,
                "savings_potential_score": 12.0 + i,
                "anomaly_control_score": 5.0,
                "score_date": date.today() - timedelta(days=i)
            }
            service.store_health_score(test_user.id, score_data)
        
        # Get trends
        trends = service.get_score_trends(test_user.id)
        
        assert "weekly_trend" in trends
        assert "monthly_trend" in trends
        assert "weekly_direction" in trends
        assert "monthly_direction" in trends
        assert len(trends["weekly_trend"]) > 0
    
    def test_recalculate_daily_score(self, db_session, test_user):
        """Test recalculating and storing daily score
        
        Requirements: 5.7
        """
        service = HealthScoreService(db_session)
        
        # Recalculate score
        result = service.recalculate_daily_score(test_user.id)
        
        assert result is not None
        assert "total_score" in result
        
        # Verify it was stored
        latest = service.get_latest_score(test_user.id)
        assert latest is not None
        assert latest["total_score"] == result["total_score"]
    
    def test_recalculate_daily_score_updates_existing(self, db_session, test_user):
        """Test that recalculating updates existing score for today
        
        Requirements: 5.7
        """
        service = HealthScoreService(db_session)
        
        # Calculate score first time
        result1 = service.recalculate_daily_score(test_user.id)
        
        # Add some data to change the score
        budget = Budget(
            user_id=test_user.id,
            category="Food",
            monthly_limit=Decimal("500.00"),
            used_amount=Decimal("400.00"),
            start_date=date.today()
        )
        db_session.add(budget)
        db_session.commit()
        
        # Recalculate score
        result2 = service.recalculate_daily_score(test_user.id)
        
        # Should have updated, not created new record
        scores_today = db_session.query(HealthScore).filter(
            HealthScore.user_id == test_user.id,
            HealthScore.score_date == date.today()
        ).all()
        
        assert len(scores_today) == 1
        assert result2["total_score"] != result1["total_score"]
