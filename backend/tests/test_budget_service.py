"""
Unit tests for budget service.
Tests the budget tracking, metrics calculation, and alert generation.
"""
import pytest
from unittest.mock import Mock, MagicMock
from datetime import date, datetime
from decimal import Decimal
from app.services.budget_service import BudgetService
from app.models import Budget, Expense


class TestBudgetService:
    """Test suite for BudgetService"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.db = Mock()
        self.service = BudgetService(self.db)
    
    def test_update_budget_usage(self):
        """Test updating budget usage when expense is added"""
        # Create mock budget
        mock_budget = Budget(
            id=1,
            user_id=1,
            category="Food",
            monthly_limit=Decimal("500.00"),
            used_amount=Decimal("100.00"),
            start_date=date.today()
        )
        
        # Mock database query
        self.db.query.return_value.filter.return_value.first.return_value = mock_budget
        
        # Update budget usage
        result = self.service.update_budget_usage(1, "Food", Decimal("50.00"))
        
        # Verify budget was updated
        assert result is not None
        assert result.used_amount == Decimal("150.00")
        self.db.commit.assert_called_once()
    
    def test_update_budget_usage_no_budget(self):
        """Test updating budget usage when no budget exists"""
        # Mock database query returning None
        self.db.query.return_value.filter.return_value.first.return_value = None
        
        # Update budget usage
        result = self.service.update_budget_usage(1, "Food", Decimal("50.00"))
        
        # Verify None is returned
        assert result is None
    
    def test_get_budget_metrics(self):
        """Test calculating budget metrics"""
        mock_budget = Budget(
            id=1,
            user_id=1,
            category="Food",
            monthly_limit=Decimal("500.00"),
            used_amount=Decimal("400.00"),
            start_date=date.today()
        )
        
        metrics = self.service.get_budget_metrics(mock_budget)
        
        assert metrics["remaining_amount"] == Decimal("100.00")
        assert metrics["percentage_used"] == 80.0
    
    def test_get_budget_metrics_zero_limit(self):
        """Test calculating metrics with zero monthly limit"""
        mock_budget = Budget(
            id=1,
            user_id=1,
            category="Food",
            monthly_limit=Decimal("0.00"),
            used_amount=Decimal("0.00"),
            start_date=date.today()
        )
        
        metrics = self.service.get_budget_metrics(mock_budget)
        
        assert metrics["percentage_used"] == 0.0
    
    def test_generate_budget_alerts_warning(self):
        """Test generating warning alert when usage > 80%"""
        mock_budget = Budget(
            id=1,
            user_id=1,
            category="Food",
            monthly_limit=Decimal("500.00"),
            used_amount=Decimal("450.00"),  # 90%
            start_date=date.today()
        )
        
        alerts = self.service.generate_budget_alerts(mock_budget)
        
        assert len(alerts) == 1
        assert alerts[0]["alert_type"] == "warning"
        assert alerts[0]["category"] == "Food"
        assert alerts[0]["percentage_used"] == 90.0
    
    def test_generate_budget_alerts_critical(self):
        """Test generating critical alert when usage > 100%"""
        mock_budget = Budget(
            id=1,
            user_id=1,
            category="Food",
            monthly_limit=Decimal("500.00"),
            used_amount=Decimal("600.00"),  # 120%
            start_date=date.today()
        )
        
        alerts = self.service.generate_budget_alerts(mock_budget)
        
        assert len(alerts) == 1
        assert alerts[0]["alert_type"] == "critical"
        assert alerts[0]["category"] == "Food"
        assert alerts[0]["percentage_used"] == 120.0
    
    def test_generate_budget_alerts_none(self):
        """Test no alerts when usage < 80%"""
        mock_budget = Budget(
            id=1,
            user_id=1,
            category="Food",
            monthly_limit=Decimal("500.00"),
            used_amount=Decimal("300.00"),  # 60%
            start_date=date.today()
        )
        
        alerts = self.service.generate_budget_alerts(mock_budget)
        
        assert len(alerts) == 0
    
    def test_reset_monthly_budgets(self):
        """Test resetting all budgets for a user"""
        mock_budgets = [
            Budget(id=1, user_id=1, category="Food", monthly_limit=Decimal("500.00"), 
                   used_amount=Decimal("400.00"), start_date=date.today()),
            Budget(id=2, user_id=1, category="Transport", monthly_limit=Decimal("200.00"), 
                   used_amount=Decimal("150.00"), start_date=date.today())
        ]
        
        self.db.query.return_value.filter.return_value.all.return_value = mock_budgets
        
        count = self.service.reset_monthly_budgets(user_id=1)
        
        assert count == 2
        assert mock_budgets[0].used_amount == Decimal("0.0")
        assert mock_budgets[1].used_amount == Decimal("0.0")
        self.db.commit.assert_called_once()
    
    def test_calculate_budget_projection(self):
        """Test calculating projected month-end usage for a budget
        
        Requirements: 2.8
        """
        from datetime import timedelta
        from calendar import monthrange
        
        today = date.today()
        first_day = date(today.year, today.month, 1)
        days_in_month = monthrange(today.year, today.month)[1]
        
        # Create mock budget
        mock_budget = Budget(
            id=1,
            user_id=1,
            category="Food",
            monthly_limit=Decimal("500.00"),
            used_amount=Decimal("100.00"),
            start_date=first_day
        )
        
        # Create mock expenses for the current month
        mock_expenses = [
            Mock(amount=Decimal("30.00"), expense_date=first_day),
            Mock(amount=Decimal("40.00"), expense_date=first_day + timedelta(days=1)),
            Mock(amount=Decimal("30.00"), expense_date=first_day + timedelta(days=2))
        ]
        
        # Mock database query
        self.db.query.return_value.filter.return_value.all.return_value = mock_expenses
        
        # Calculate projection
        projection = self.service.calculate_budget_projection(mock_budget, 1)
        
        # Verify projection contains required fields
        assert "current_spending" in projection
        assert "daily_average" in projection
        assert "days_remaining" in projection
        assert "projected_month_end_usage" in projection
        
        # Verify calculations
        assert projection["current_spending"] == 100.00
        assert projection["daily_average"] > 0
        assert projection["days_remaining"] >= 0
        assert projection["projected_month_end_usage"] >= projection["current_spending"]
    
    def test_calculate_budget_projection_no_expenses(self):
        """Test projection calculation with no expenses
        
        Requirements: 2.8
        """
        today = date.today()
        first_day = date(today.year, today.month, 1)
        
        mock_budget = Budget(
            id=1,
            user_id=1,
            category="Food",
            monthly_limit=Decimal("500.00"),
            used_amount=Decimal("0.00"),
            start_date=first_day
        )
        
        # Mock no expenses
        self.db.query.return_value.filter.return_value.all.return_value = []
        
        projection = self.service.calculate_budget_projection(mock_budget, 1)
        
        assert projection["current_spending"] == 0.00
        assert projection["daily_average"] == 0.00
        assert projection["projected_month_end_usage"] == 0.00

