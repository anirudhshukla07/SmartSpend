"""
Tests for Chatbot Service

Tests the natural language chatbot interface functionality.
"""

import pytest
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import Mock, patch
from app.services.chatbot_service import ChatbotService
from app.models import User, Expense, Budget, Anomaly


@pytest.fixture
def mock_db():
    """Create a mock database session."""
    return Mock()


@pytest.fixture
def chatbot_service(mock_db):
    """Create a ChatbotService instance with mock database."""
    return ChatbotService(mock_db)


@pytest.fixture
def sample_user():
    """Create a sample user."""
    user = User(
        id=1,
        name="Test User",
        email="test@example.com",
        password_hash="hashed_password"
    )
    return user


@pytest.fixture
def sample_expenses():
    """Create sample expenses."""
    today = date.today()
    return [
        Expense(
            id=1,
            user_id=1,
            merchant="Grocery Store",
            amount=Decimal("50.00"),
            expense_date=today,
            category="Food"
        ),
        Expense(
            id=2,
            user_id=1,
            merchant="Gas Station",
            amount=Decimal("40.00"),
            expense_date=today - timedelta(days=1),
            category="Transport"
        ),
        Expense(
            id=3,
            user_id=1,
            merchant="Restaurant",
            amount=Decimal("30.00"),
            expense_date=today - timedelta(days=2),
            category="Food"
        )
    ]


class TestChatbotService:
    """Test cases for ChatbotService."""
    
    def test_needs_clarification_short_query(self, chatbot_service):
        """Test that short queries need clarification."""
        assert chatbot_service._needs_clarification("help") == True
        assert chatbot_service._needs_clarification("what") == True
        assert chatbot_service._needs_clarification("?") == True
    
    def test_needs_clarification_specific_query(self, chatbot_service):
        """Test that specific queries don't need clarification."""
        assert chatbot_service._needs_clarification("How much did I spend on food this month?") == False
        assert chatbot_service._needs_clarification("Am I over budget?") == False
    
    def test_ask_clarification(self, chatbot_service):
        """Test clarification message generation."""
        response = chatbot_service._ask_clarification("help")
        assert "I can help you with" in response
        
        response = chatbot_service._ask_clarification("spending")
        assert "spending" in response.lower()
    
    def test_identify_intent_spending_total(self, chatbot_service):
        """Test intent detection for spending total queries."""
        intent = chatbot_service._identify_intent("How much did I spend this month?")
        assert intent == "spending_total"
        
        intent = chatbot_service._identify_intent("What's my total spending?")
        assert intent == "spending_total"
    
    def test_identify_intent_spending_category(self, chatbot_service):
        """Test intent detection for category spending queries."""
        intent = chatbot_service._identify_intent("How much did I spend on food?")
        assert intent == "spending_category"
        
        intent = chatbot_service._identify_intent("Show me my transport expenses")
        assert intent == "spending_category"
    
    def test_identify_intent_budget_status(self, chatbot_service):
        """Test intent detection for budget queries."""
        intent = chatbot_service._identify_intent("Am I over budget?")
        assert intent == "budget_status"
        
        intent = chatbot_service._identify_intent("What's my budget status?")
        assert intent == "budget_status"
    
    def test_identify_intent_anomalies(self, chatbot_service):
        """Test intent detection for anomaly queries."""
        intent = chatbot_service._identify_intent("Show me unusual transactions")
        assert intent == "anomalies"
        
        intent = chatbot_service._identify_intent("Any suspicious expenses?")
        assert intent == "anomalies"
    
    def test_identify_intent_predictions(self, chatbot_service):
        """Test intent detection for prediction queries."""
        intent = chatbot_service._identify_intent("Will I exceed my budget?")
        assert intent == "predictions"
        
        intent = chatbot_service._identify_intent("What's my month end forecast?")
        assert intent == "predictions"
    
    def test_identify_intent_advice(self, chatbot_service):
        """Test intent detection for advice queries."""
        intent = chatbot_service._identify_intent("Where am I overspending?")
        assert intent == "advice"
        
        intent = chatbot_service._identify_intent("Give me some savings tips")
        assert intent == "advice"
    
    def test_extract_category(self, chatbot_service):
        """Test category extraction from queries."""
        category = chatbot_service._extract_category("How much did I spend on food?")
        assert category == "Food"
        
        category = chatbot_service._extract_category("Show me transport expenses")
        assert category == "Transport"
        
        category = chatbot_service._extract_category("What's my total spending?")
        assert category is None
    
    def test_build_context_string_basic(self, chatbot_service):
        """Test context string building with basic data."""
        context_data = {
            "current_month_spending": 150.00,
            "current_week_spending": 50.00,
            "today_spending": 20.00
        }
        
        context = chatbot_service._build_context_string(context_data, "spending_total")
        
        assert "Current month spending: $150.00" in context
        assert "Current week spending: $50.00" in context
        assert "Today's spending: $20.00" in context
    
    def test_build_context_string_with_categories(self, chatbot_service):
        """Test context string building with category breakdown."""
        context_data = {
            "current_month_spending": 150.00,
            "spending_breakdown": [
                {"category": "Food", "total": 80.00},
                {"category": "Transport", "total": 70.00}
            ]
        }
        
        context = chatbot_service._build_context_string(context_data, "spending_total")
        
        assert "Spending by category:" in context
        assert "Food: $80.00" in context
        assert "Transport: $70.00" in context
    
    def test_build_context_string_with_budgets(self, chatbot_service):
        """Test context string building with budget data."""
        context_data = {
            "current_month_spending": 150.00,
            "budgets": [
                {
                    "category": "Food",
                    "monthly_limit": 100.00,
                    "used_amount": 80.00,
                    "percentage_used": 80.0
                }
            ]
        }
        
        context = chatbot_service._build_context_string(context_data, "budget_status")
        
        assert "Budgets:" in context
        assert "Food: $80.00 / $100.00" in context
        assert "80.0% used" in context
    
    def test_generate_fallback_response_spending(self, chatbot_service):
        """Test fallback response for spending queries."""
        context_data = {"current_month_spending": 150.00}
        
        response = chatbot_service._generate_fallback_response("spending_total", context_data)
        
        assert "$150.00" in response
        assert "month" in response.lower()
    
    def test_generate_fallback_response_budget(self, chatbot_service):
        """Test fallback response for budget queries."""
        context_data = {
            "budgets": [
                {"percentage_used": 90.0},
                {"percentage_used": 110.0}
            ]
        }
        
        response = chatbot_service._generate_fallback_response("budget_status", context_data)
        
        assert "budget" in response.lower()
    
    def test_generate_fallback_response_no_budgets(self, chatbot_service):
        """Test fallback response when no budgets exist."""
        context_data = {"budgets": []}
        
        response = chatbot_service._generate_fallback_response("budget_status", context_data)
        
        assert "don't have any budgets" in response.lower()
    
    def test_generate_fallback_response_anomalies(self, chatbot_service):
        """Test fallback response for anomaly queries."""
        context_data = {"anomalies": [{"id": 1}, {"id": 2}]}
        
        response = chatbot_service._generate_fallback_response("anomalies", context_data)
        
        assert "2" in response
        assert "unusual" in response.lower()
    
    def test_generate_fallback_response_no_anomalies(self, chatbot_service):
        """Test fallback response when no anomalies exist."""
        context_data = {"anomalies": []}
        
        response = chatbot_service._generate_fallback_response("anomalies", context_data)
        
        assert "No unusual transactions" in response
    
    @patch('app.services.chatbot_service.llm_service')
    def test_process_query_with_clarification(self, mock_llm, chatbot_service):
        """Test that ambiguous queries trigger clarification."""
        response = chatbot_service.process_query(1, "help", None)
        
        assert "I can help you with" in response
        # LLM should not be called for clarification
        mock_llm.generate_completion.assert_not_called()
    
    @patch('app.services.chatbot_service.llm_service')
    @patch('app.services.chatbot_service.BudgetService')
    @patch('app.services.chatbot_service.PredictionService')
    @patch('app.services.chatbot_service.CoachService')
    def test_process_query_calls_llm(self, mock_coach, mock_pred, mock_budget, mock_llm, mock_db):
        """Test that specific queries call LLM service."""
        # Mock LLM response
        mock_llm.generate_completion.return_value = "You spent $150 this month."
        
        # Mock database queries for spending data
        mock_db.query.return_value.filter.return_value.scalar.return_value = Decimal("150.00")
        mock_db.query.return_value.filter.return_value.group_by.return_value.all.return_value = []
        
        # Mock budget service
        mock_budget_instance = Mock()
        mock_budget_instance.get_all_budgets_with_metrics.return_value = []
        mock_budget.return_value = mock_budget_instance
        
        # Create service with mocked dependencies
        service = ChatbotService(mock_db)
        response = service.process_query(1, "How much did I spend this month?", None)
        
        # Verify LLM was called
        mock_llm.generate_completion.assert_called_once()
        assert response == "You spent $150 this month."


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
