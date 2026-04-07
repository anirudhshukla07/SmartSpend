"""
Chatbot Service Module

Provides natural language interface for querying financial data.
Integrates with LLM service and other financial services to answer user queries.

Requirements: 7.1, 7.2, 7.3, 7.5, 7.6, 7.7, 7.8, 15.1-15.9
"""

import logging
from typing import Dict, List, Optional
from datetime import date, datetime, timedelta
from calendar import monthrange
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models import Expense, Budget, Anomaly
from app.services.llm_service import llm_service
from app.services.budget_service import BudgetService
from app.services.prediction_service import PredictionService
from app.services.coach_service import CoachService

logger = logging.getLogger(__name__)


class ChatbotService:
    """
    Service for processing natural language queries about financial data.
    
    Features:
    - Query understanding and intent detection
    - Data retrieval based on intent
    - LLM-based response generation
    - Conversation context management
    - Clarification handling
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.budget_service = BudgetService(db)
        self.prediction_service = PredictionService(db)
        self.coach_service = CoachService(db)
    
    def process_query(
        self,
        user_id: int,
        query: str,
        conversation_history: Optional[List[Dict]] = None
    ) -> str:
        """
        Process a natural language query and generate a response.
        
        Args:
            user_id: The user's ID
            query: Natural language query from user
            conversation_history: Optional list of previous messages for context
        
        Returns:
            Natural language response string
        
        Requirements: 7.1, 7.2, 7.3, 7.5, 7.6, 7.7, 15.1-15.9
        """
        logger.info(f"Processing query for user {user_id}: {query[:100]}")
        
        # Detect if query is ambiguous and needs clarification
        if self._needs_clarification(query):
            return self._ask_clarification(query)
        
        # Identify query intent
        intent = self._identify_intent(query, conversation_history)
        logger.info(f"Detected intent: {intent}")
        
        # Retrieve relevant data based on intent
        context_data = self._retrieve_data(user_id, intent, query)
        
        # Generate response using LLM
        response = self._generate_response(query, context_data, intent, conversation_history)
        
        return response

    
    def _needs_clarification(self, query: str) -> bool:
        """
        Detect if a query is ambiguous and needs clarification.
        
        Args:
            query: User query
        
        Returns:
            True if clarification is needed
        
        Requirements: 7.8, 15.9
        """
        # Check for very short or vague queries
        query_lower = query.lower().strip()
        
        vague_queries = [
            "help", "what", "how", "show", "tell me", "info", "status",
            "?", "spending", "budget", "money"
        ]
        
        # If query is too short or matches vague patterns
        if len(query_lower) < 5 or query_lower in vague_queries:
            return True
        
        # Check for queries without specific context
        ambiguous_patterns = [
            "how much",
            "what is",
            "tell me about",
            "show me"
        ]
        
        for pattern in ambiguous_patterns:
            if query_lower.startswith(pattern) and len(query_lower) < 20:
                return True
        
        return False
    
    def _ask_clarification(self, query: str) -> str:
        """
        Generate a clarification question for ambiguous queries.
        
        Args:
            query: Ambiguous query
        
        Returns:
            Clarification question
        
        Requirements: 7.8, 15.9
        """
        clarifications = {
            "spending": "What would you like to know about your spending? For example:\n- Total spending this month\n- Spending by category\n- Spending trends",
            "budget": "What would you like to know about your budgets? For example:\n- Budget status\n- Remaining budget\n- Budget alerts",
            "help": "I can help you with:\n- Spending totals and breakdowns\n- Budget status and alerts\n- Anomalies and unusual transactions\n- Spending predictions\n- Savings advice\n\nWhat would you like to know?",
            "default": "I'd be happy to help! Could you be more specific? For example:\n- 'How much did I spend on food this month?'\n- 'Am I over budget?'\n- 'What are my unusual transactions?'\n- 'Will I exceed my budget?'"
        }
        
        query_lower = query.lower()
        for key in clarifications:
            if key in query_lower:
                return clarifications[key]
        
        return clarifications["default"]
    
    def _identify_intent(
        self,
        query: str,
        conversation_history: Optional[List[Dict]] = None
    ) -> str:
        """
        Identify the intent of a user query.
        
        Intents:
        - spending_total: Query about total spending
        - spending_category: Query about category-specific spending
        - budget_status: Query about budget status
        - anomalies: Query about unusual transactions
        - predictions: Query about future spending
        - advice: Query for financial advice or savings tips
        - general: General financial question
        
        Args:
            query: User query
            conversation_history: Previous conversation for context
        
        Returns:
            Intent string
        
        Requirements: 7.2, 7.5
        """
        query_lower = query.lower()
        
        # Spending total patterns
        spending_total_keywords = [
            "total spending", "how much spent", "total expenses",
            "spent this month", "spent this week", "spent today",
            "how much did i spend", "what did i spend"
        ]
        
        # Category spending patterns
        category_keywords = [
            "food", "transport", "shopping", "entertainment",
            "bills", "healthcare", "education", "category"
        ]
        
        # Prediction patterns
        prediction_keywords = [
            "predict", "forecast", "will i", "going to",
            "exceed", "month end", "next week", "will i exceed"
        ]
        
        # Budget patterns
        budget_keywords = [
            "budget", "over budget", "under budget", "remaining",
            "budget status", "budget limit"
        ]
        
        # Anomaly patterns
        anomaly_keywords = [
            "unusual", "anomaly", "anomalies", "strange",
            "unexpected", "suspicious", "odd transaction"
        ]
        
        # Advice patterns
        advice_keywords = [
            "advice", "tip", "suggest", "recommend",
            "save", "saving", "overspending", "where am i"
        ]
        
        # Check for prediction queries first (before budget)
        if any(keyword in query_lower for keyword in prediction_keywords):
            return "predictions"
        
        # Check for spending total
        if any(keyword in query_lower for keyword in spending_total_keywords):
            # Check if it's category-specific
            if any(cat in query_lower for cat in category_keywords):
                return "spending_category"
            return "spending_total"
        
        # Check for category spending
        if any(cat in query_lower for cat in category_keywords):
            return "spending_category"
        
        # Check for anomaly queries
        if any(keyword in query_lower for keyword in anomaly_keywords):
            return "anomalies"
        
        # Check for budget queries
        if any(keyword in query_lower for keyword in budget_keywords):
            return "budget_status"
        
        # Check for advice queries
        if any(keyword in query_lower for keyword in advice_keywords):
            return "advice"
        
        # Default to general
        return "general"

    
    def _retrieve_data(self, user_id: int, intent: str, query: str) -> Dict:
        """
        Retrieve relevant financial data based on query intent.
        
        Args:
            user_id: The user's ID
            intent: Detected intent
            query: Original query for additional context
        
        Returns:
            Dictionary containing relevant data
        
        Requirements: 7.2, 7.5
        """
        data = {}
        today = date.today()
        
        # Always include basic spending info
        data["current_month_spending"] = self._get_month_spending(user_id, today)
        data["current_week_spending"] = self._get_week_spending(user_id, today)
        data["today_spending"] = self._get_today_spending(user_id, today)
        
        # Intent-specific data retrieval
        if intent == "spending_total":
            data["spending_breakdown"] = self._get_spending_breakdown(user_id, today)
        
        elif intent == "spending_category":
            # Extract category from query
            category = self._extract_category(query)
            if category:
                data["category"] = category
                data["category_spending"] = self._get_category_spending(user_id, category, today)
            data["all_categories"] = self._get_spending_breakdown(user_id, today)
        
        elif intent == "budget_status":
            data["budgets"] = self.budget_service.get_all_budgets_with_metrics(user_id)
            data["budget_alerts"] = self.budget_service.get_all_budget_alerts(user_id)
        
        elif intent == "anomalies":
            data["anomalies"] = self._get_anomalies(user_id)
        
        elif intent == "predictions":
            data["predictions"] = self.prediction_service.calculate_predictions(user_id)
        
        elif intent == "advice":
            data["insights"] = self.coach_service.generate_insights(user_id)
            data["predictions"] = self.prediction_service.calculate_predictions(user_id)
            data["budgets"] = self.budget_service.get_all_budgets_with_metrics(user_id)
        
        else:  # general
            # Provide comprehensive data
            data["budgets"] = self.budget_service.get_all_budgets_with_metrics(user_id)
            data["spending_breakdown"] = self._get_spending_breakdown(user_id, today)
        
        return data
    
    def _get_month_spending(self, user_id: int, today: date) -> float:
        """Get total spending for current month."""
        first_day = date(today.year, today.month, 1)
        
        total = self.db.query(func.sum(Expense.amount)).filter(
            Expense.user_id == user_id,
            Expense.expense_date >= first_day,
            Expense.expense_date <= today
        ).scalar()
        
        return float(total or 0)
    
    def _get_week_spending(self, user_id: int, today: date) -> float:
        """Get total spending for current week."""
        week_start = today - timedelta(days=today.weekday())
        
        total = self.db.query(func.sum(Expense.amount)).filter(
            Expense.user_id == user_id,
            Expense.expense_date >= week_start,
            Expense.expense_date <= today
        ).scalar()
        
        return float(total or 0)
    
    def _get_today_spending(self, user_id: int, today: date) -> float:
        """Get total spending for today."""
        total = self.db.query(func.sum(Expense.amount)).filter(
            Expense.user_id == user_id,
            Expense.expense_date == today
        ).scalar()
        
        return float(total or 0)
    
    def _get_spending_breakdown(self, user_id: int, today: date) -> List[Dict]:
        """Get spending breakdown by category for current month."""
        first_day = date(today.year, today.month, 1)
        
        category_totals = self.db.query(
            Expense.category,
            func.sum(Expense.amount).label('total')
        ).filter(
            Expense.user_id == user_id,
            Expense.expense_date >= first_day,
            Expense.expense_date <= today,
            Expense.category.isnot(None)
        ).group_by(Expense.category).all()
        
        return [
            {"category": cat, "total": float(total or 0)}
            for cat, total in category_totals
        ]
    
    def _extract_category(self, query: str) -> Optional[str]:
        """Extract category name from query."""
        query_lower = query.lower()
        
        categories = [
            "food", "transport", "shopping", "entertainment",
            "bills", "healthcare", "education", "other"
        ]
        
        for category in categories:
            if category in query_lower:
                return category.capitalize()
        
        return None
    
    def _get_category_spending(self, user_id: int, category: str, today: date) -> Dict:
        """Get spending details for a specific category."""
        first_day = date(today.year, today.month, 1)
        
        # Current month
        current_total = self.db.query(func.sum(Expense.amount)).filter(
            Expense.user_id == user_id,
            Expense.category == category,
            Expense.expense_date >= first_day,
            Expense.expense_date <= today
        ).scalar()
        
        # Previous month
        if today.month == 1:
            prev_month = 12
            prev_year = today.year - 1
        else:
            prev_month = today.month - 1
            prev_year = today.year
        
        prev_first = date(prev_year, prev_month, 1)
        prev_last = date(prev_year, prev_month, monthrange(prev_year, prev_month)[1])
        
        prev_total = self.db.query(func.sum(Expense.amount)).filter(
            Expense.user_id == user_id,
            Expense.category == category,
            Expense.expense_date >= prev_first,
            Expense.expense_date <= prev_last
        ).scalar()
        
        return {
            "current_month": float(current_total or 0),
            "previous_month": float(prev_total or 0)
        }
    
    def _get_anomalies(self, user_id: int) -> List[Dict]:
        """Get recent anomalies for user."""
        anomalies = self.db.query(Anomaly).join(Expense).filter(
            Expense.user_id == user_id,
            Anomaly.is_dismissed == False
        ).order_by(Anomaly.created_at.desc()).limit(10).all()
        
        result = []
        for anomaly in anomalies:
            expense = self.db.query(Expense).filter(Expense.id == anomaly.expense_id).first()
            if expense:
                result.append({
                    "id": anomaly.id,
                    "type": anomaly.anomaly_type,
                    "severity": anomaly.severity,
                    "reason": anomaly.reason,
                    "merchant": expense.merchant,
                    "amount": float(expense.amount or 0),
                    "date": expense.expense_date.isoformat() if expense.expense_date else None
                })
        
        return result

    
    def _generate_response(
        self,
        query: str,
        context_data: Dict,
        intent: str,
        conversation_history: Optional[List[Dict]] = None
    ) -> str:
        """
        Generate natural language response using LLM.
        
        Args:
            query: User query
            context_data: Retrieved financial data
            intent: Detected intent
            conversation_history: Previous conversation for context
        
        Returns:
            Natural language response
        
        Requirements: 7.3, 7.6, 15.2, 15.3, 15.4, 15.5
        """
        # Build context string from data
        context = self._build_context_string(context_data, intent)
        
        # Build conversation context
        conversation_context = ""
        if conversation_history:
            conversation_context = "\n\nPrevious conversation:\n"
            for msg in conversation_history[-3:]:  # Last 3 messages for context
                role = msg.get("role", "user")
                content = msg.get("content", "")
                conversation_context += f"{role}: {content}\n"
        
        # Create system message
        system_message = """You are a helpful AI financial coach assistant. 
You help users understand their spending, budgets, and financial health.
Provide clear, concise, and actionable advice.
Use the provided financial data to answer questions accurately.
Be friendly and supportive in your responses.
Format numbers as currency with $ symbol and 2 decimal places.
Keep responses under 200 words unless more detail is specifically requested."""
        
        # Create prompt
        prompt = f"""User Question: {query}

Financial Data:
{context}
{conversation_context}

Please provide a helpful, accurate response based on the financial data above.
If the data shows concerning patterns, mention them constructively.
If asked for advice, provide specific, actionable suggestions."""
        
        # Generate response using LLM
        response = llm_service.generate_completion(
            prompt=prompt,
            system_message=system_message,
            temperature=0.7,
            max_tokens=500
        )
        
        # Handle fallback if LLM fails
        if not response or "unable to process" in response.lower():
            return self._generate_fallback_response(intent, context_data)
        
        return response
    
    def _build_context_string(self, context_data: Dict, intent: str) -> str:
        """
        Build a formatted context string from data.
        
        Args:
            context_data: Retrieved financial data
            intent: Query intent
        
        Returns:
            Formatted context string
        """
        context_parts = []
        
        # Basic spending info
        if "current_month_spending" in context_data:
            context_parts.append(f"Current month spending: ${context_data['current_month_spending']:.2f}")
        
        if "current_week_spending" in context_data:
            context_parts.append(f"Current week spending: ${context_data['current_week_spending']:.2f}")
        
        if "today_spending" in context_data:
            context_parts.append(f"Today's spending: ${context_data['today_spending']:.2f}")
        
        # Category breakdown
        if "spending_breakdown" in context_data:
            context_parts.append("\nSpending by category:")
            for item in context_data["spending_breakdown"]:
                context_parts.append(f"  - {item['category']}: ${item['total']:.2f}")
        
        # Category-specific
        if "category" in context_data and "category_spending" in context_data:
            cat = context_data["category"]
            spending = context_data["category_spending"]
            context_parts.append(f"\n{cat} spending:")
            context_parts.append(f"  Current month: ${spending['current_month']:.2f}")
            context_parts.append(f"  Previous month: ${spending['previous_month']:.2f}")
        
        # Budget info
        if "budgets" in context_data:
            context_parts.append("\nBudgets:")
            for budget in context_data["budgets"]:
                context_parts.append(
                    f"  - {budget['category']}: ${budget['used_amount']:.2f} / ${budget['monthly_limit']:.2f} "
                    f"({budget['percentage_used']:.1f}% used)"
                )
        
        if "budget_alerts" in context_data and context_data["budget_alerts"]:
            context_parts.append("\nBudget alerts:")
            for alert in context_data["budget_alerts"]:
                context_parts.append(f"  - {alert['message']}")
        
        # Anomalies
        if "anomalies" in context_data and context_data["anomalies"]:
            context_parts.append(f"\nUnusual transactions ({len(context_data['anomalies'])}):")
            for anomaly in context_data["anomalies"][:5]:  # Top 5
                context_parts.append(
                    f"  - {anomaly['merchant']}: ${anomaly['amount']:.2f} ({anomaly['reason']})"
                )
        
        # Predictions
        if "predictions" in context_data:
            pred = context_data["predictions"]
            if "month_end_prediction" in pred:
                mep = pred["month_end_prediction"]
                context_parts.append(
                    f"\nMonth-end prediction: ${mep['month_end_total']:.2f} "
                    f"(${mep['days_remaining']} days remaining)"
                )
        
        # Insights
        if "insights" in context_data:
            insights = context_data["insights"]
            
            if insights.get("warnings"):
                context_parts.append("\nWarnings:")
                for warning in insights["warnings"][:3]:
                    context_parts.append(f"  - {warning['message']}")
            
            if insights.get("suggestions"):
                context_parts.append("\nSuggestions:")
                for suggestion in insights["suggestions"][:3]:
                    context_parts.append(f"  - {suggestion['message']}")
        
        return "\n".join(context_parts)
    
    def _generate_fallback_response(self, intent: str, context_data: Dict) -> str:
        """
        Generate a fallback response when LLM fails.
        
        Args:
            intent: Query intent
            context_data: Retrieved financial data
        
        Returns:
            Fallback response string
        """
        if intent == "spending_total":
            return f"Your total spending this month is ${context_data.get('current_month_spending', 0):.2f}."
        
        elif intent == "budget_status":
            budgets = context_data.get("budgets", [])
            if not budgets:
                return "You don't have any budgets set up yet. Would you like to create one?"
            
            over_budget = [b for b in budgets if b["percentage_used"] > 100]
            if over_budget:
                return f"You have {len(over_budget)} budget(s) that are over limit. Check your budget page for details."
            
            return "Your budgets are looking good! You're staying within your limits."
        
        elif intent == "anomalies":
            anomalies = context_data.get("anomalies", [])
            if not anomalies:
                return "No unusual transactions detected recently."
            
            return f"You have {len(anomalies)} unusual transaction(s). Check your anomalies page for details."
        
        elif intent == "predictions":
            pred = context_data.get("predictions", {})
            if "month_end_prediction" in pred:
                total = pred["month_end_prediction"]["month_end_total"]
                return f"Based on your current spending, you're projected to spend ${total:.2f} by month end."
            
            return "I don't have enough data to make predictions yet."
        
        else:
            return "I'm here to help with your finances. You can ask about spending, budgets, predictions, or get advice!"


def process_query(
    user_id: int,
    query: str,
    conversation_history: Optional[List[Dict]],
    db: Session
) -> str:
    """
    Process a natural language query and generate a response.
    
    Args:
        user_id: The user's ID
        query: Natural language query from user
        conversation_history: Optional list of previous messages for context
        db: Database session
    
    Returns:
        Natural language response string
    
    Requirements: 7.1, 15.1
    """
    service = ChatbotService(db)
    return service.process_query(user_id, query, conversation_history)
