"""
Category Intelligence Service Module

Provides category-based spending analysis and budget suggestions.
Requirements: 18.1, 18.2, 18.3, 18.4, 18.5, 18.6
"""

from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models import Expense, Budget
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class CategoryService:
    """
    Service for analyzing spending patterns per category.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def calculate_category_averages(self, user_id: int, category: str) -> Dict:
        """
        Calculate average spending per category over 30, 60, and 90 day periods.
        
        Args:
            user_id: The user's ID
            category: The expense category
        
        Returns:
            Dictionary with average spending for 30, 60, and 90 days
        
        Requirements: 18.1
        """
        today = date.today()
        
        # Calculate for 30, 60, and 90 days
        periods = {
            "30_day_average": 30,
            "60_day_average": 60,
            "90_day_average": 90
        }
        
        result = {}
        
        for period_name, days in periods.items():
            start_date = today - timedelta(days=days)
            
            expenses = self.db.query(Expense).filter(
                Expense.user_id == user_id,
                Expense.category == category,
                Expense.expense_date >= start_date,
                Expense.expense_date <= today
            ).all()
            
            total = sum(float(exp.amount or 0) for exp in expenses)
            average = total / days if days > 0 else 0.0
            
            result[period_name] = round(average, 2)
            result[f"{period_name}_total"] = round(total, 2)
        
        return result
    
    def get_spending_range(self, user_id: int, category: str) -> Dict:
        """
        Identify the user's typical spending range for each category.
        
        Args:
            user_id: The user's ID
            category: The expense category
        
        Returns:
            Dictionary with min, max, median, and typical range
        
        Requirements: 18.2
        """
        # Get last 90 days of expenses
        today = date.today()
        start_date = today - timedelta(days=90)
        
        expenses = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.category == category,
            Expense.expense_date >= start_date,
            Expense.expense_date <= today
        ).all()
        
        if not expenses:
            return {
                "min": 0.0,
                "max": 0.0,
                "median": 0.0,
                "typical_low": 0.0,
                "typical_high": 0.0,
                "count": 0
            }
        
        amounts = sorted([float(exp.amount or 0) for exp in expenses])
        count = len(amounts)
        
        # Calculate statistics
        min_amount = amounts[0]
        max_amount = amounts[-1]
        
        # Calculate median
        if count % 2 == 0:
            median = (amounts[count // 2 - 1] + amounts[count // 2]) / 2
        else:
            median = amounts[count // 2]
        
        # Calculate typical range (25th to 75th percentile)
        q1_index = count // 4
        q3_index = (3 * count) // 4
        typical_low = amounts[q1_index] if q1_index < count else min_amount
        typical_high = amounts[q3_index] if q3_index < count else max_amount
        
        return {
            "min": round(min_amount, 2),
            "max": round(max_amount, 2),
            "median": round(median, 2),
            "typical_low": round(typical_low, 2),
            "typical_high": round(typical_high, 2),
            "count": count
        }

    def get_all_category_averages(self, user_id: int) -> Dict[str, Dict]:
        """
        Get average spending for all categories with expenses.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary mapping category names to their averages
        
        Requirements: 18.1
        """
        # Get all unique categories for this user
        categories = self.db.query(Expense.category).filter(
            Expense.user_id == user_id,
            Expense.category.isnot(None)
        ).distinct().all()
        
        result = {}
        for (category,) in categories:
            result[category] = self.calculate_category_averages(user_id, category)
        
        return result
    
    def get_all_spending_ranges(self, user_id: int) -> Dict[str, Dict]:
        """
        Get spending ranges for all categories.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary mapping category names to their spending ranges
        
        Requirements: 18.2
        """
        # Get all unique categories for this user
        categories = self.db.query(Expense.category).filter(
            Expense.user_id == user_id,
            Expense.category.isnot(None)
        ).distinct().all()
        
        result = {}
        for (category,) in categories:
            result[category] = self.get_spending_range(user_id, category)
        
        return result

    def detect_spending_trend(self, user_id: int, category: str) -> Dict:
        """
        Detect upward/downward trends per category.
        
        Args:
            user_id: The user's ID
            category: The expense category
        
        Returns:
            Dictionary with trend direction and percentage change
        
        Requirements: 18.3
        """
        today = date.today()
        
        # Compare last 30 days vs previous 30 days
        current_period_start = today - timedelta(days=30)
        previous_period_start = today - timedelta(days=60)
        previous_period_end = today - timedelta(days=31)
        
        # Get current period expenses
        current_expenses = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.category == category,
            Expense.expense_date >= current_period_start,
            Expense.expense_date <= today
        ).all()
        
        # Get previous period expenses
        previous_expenses = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.category == category,
            Expense.expense_date >= previous_period_start,
            Expense.expense_date <= previous_period_end
        ).all()
        
        current_total = sum(float(exp.amount or 0) for exp in current_expenses)
        previous_total = sum(float(exp.amount or 0) for exp in previous_expenses)
        
        # Calculate trend
        if previous_total > 0:
            percentage_change = ((current_total - previous_total) / previous_total) * 100
        else:
            percentage_change = 0.0 if current_total == 0 else 100.0
        
        # Determine trend direction
        if abs(percentage_change) < 5:
            trend = "stable"
        elif percentage_change > 0:
            trend = "upward"
        else:
            trend = "downward"
        
        return {
            "category": category,
            "trend": trend,
            "percentage_change": round(percentage_change, 2),
            "current_period_total": round(current_total, 2),
            "previous_period_total": round(previous_total, 2)
        }
    
    def get_frequent_merchants(self, user_id: int, category: str, limit: int = 5) -> List[Dict]:
        """
        Identify the user's most frequent merchants per category.
        
        Args:
            user_id: The user's ID
            category: The expense category
            limit: Maximum number of merchants to return
        
        Returns:
            List of dictionaries with merchant name, count, and total spending
        
        Requirements: 18.4
        """
        today = date.today()
        start_date = today - timedelta(days=90)
        
        # Query expenses grouped by merchant
        merchant_data = self.db.query(
            Expense.merchant,
            func.count(Expense.id).label('count'),
            func.sum(Expense.amount).label('total')
        ).filter(
            Expense.user_id == user_id,
            Expense.category == category,
            Expense.merchant.isnot(None),
            Expense.expense_date >= start_date,
            Expense.expense_date <= today
        ).group_by(Expense.merchant).order_by(func.count(Expense.id).desc()).limit(limit).all()
        
        result = []
        for merchant, count, total in merchant_data:
            result.append({
                "merchant": merchant,
                "transaction_count": count,
                "total_spent": round(float(total or 0), 2)
            })
        
        return result
    
    def get_all_category_trends(self, user_id: int) -> Dict[str, Dict]:
        """
        Get spending trends for all categories.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary mapping category names to their trends
        
        Requirements: 18.3
        """
        # Get all unique categories for this user
        categories = self.db.query(Expense.category).filter(
            Expense.user_id == user_id,
            Expense.category.isnot(None)
        ).distinct().all()
        
        result = {}
        for (category,) in categories:
            result[category] = self.detect_spending_trend(user_id, category)
        
        return result
    
    def get_all_frequent_merchants(self, user_id: int) -> Dict[str, List[Dict]]:
        """
        Get frequent merchants for all categories.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary mapping category names to their frequent merchants
        
        Requirements: 18.4
        """
        # Get all unique categories for this user
        categories = self.db.query(Expense.category).filter(
            Expense.user_id == user_id,
            Expense.category.isnot(None)
        ).distinct().all()
        
        result = {}
        for (category,) in categories:
            result[category] = self.get_frequent_merchants(user_id, category)
        
        return result

    def suggest_budget_amount(self, user_id: int, category: str) -> Dict:
        """
        Suggest budget amounts based on historical spending patterns.
        
        Args:
            user_id: The user's ID
            category: The expense category
        
        Returns:
            Dictionary with suggested budget amount and reasoning
        
        Requirements: 18.5
        """
        # Get 90-day average
        averages = self.calculate_category_averages(user_id, category)
        spending_range = self.get_spending_range(user_id, category)
        
        # Calculate suggested budget (use 90-day average + 10% buffer)
        ninety_day_avg = averages.get("90_day_average", 0.0)
        daily_avg = ninety_day_avg
        
        # Convert to monthly (30 days)
        monthly_suggestion = daily_avg * 30
        
        # Add 10% buffer for flexibility
        suggested_amount = monthly_suggestion * 1.1
        
        # Round to nearest 10
        suggested_amount = round(suggested_amount / 10) * 10
        
        return {
            "category": category,
            "suggested_monthly_budget": round(suggested_amount, 2),
            "based_on_daily_average": round(daily_avg, 2),
            "typical_monthly_spending": round(monthly_suggestion, 2),
            "buffer_percentage": 10.0,
            "reasoning": f"Based on 90-day average spending of ${daily_avg:.2f}/day with 10% buffer"
        }
    
    def suggest_missing_budgets(self, user_id: int, min_transactions: int = 3) -> List[Dict]:
        """
        Suggest creating budgets for categories with regular spending but no budget.
        
        Args:
            user_id: The user's ID
            min_transactions: Minimum number of transactions to consider "regular spending"
        
        Returns:
            List of budget suggestions for categories without budgets
        
        Requirements: 18.6
        """
        today = date.today()
        start_date = today - timedelta(days=90)
        
        # Get all categories with expenses
        category_counts = self.db.query(
            Expense.category,
            func.count(Expense.id).label('count')
        ).filter(
            Expense.user_id == user_id,
            Expense.category.isnot(None),
            Expense.expense_date >= start_date,
            Expense.expense_date <= today
        ).group_by(Expense.category).all()
        
        # Get existing budgets
        existing_budgets = self.db.query(Budget.category).filter(
            Budget.user_id == user_id
        ).all()
        existing_budget_categories = {b.category for b in existing_budgets}
        
        suggestions = []
        
        for category, count in category_counts:
            # Skip if budget already exists or not enough transactions
            if category in existing_budget_categories or count < min_transactions:
                continue
            
            # Generate budget suggestion
            suggestion = self.suggest_budget_amount(user_id, category)
            suggestion["transaction_count"] = count
            suggestion["message"] = f"You have {count} transactions in {category} but no budget set"
            
            suggestions.append(suggestion)
        
        # Sort by transaction count (most active categories first)
        suggestions.sort(key=lambda x: x["transaction_count"], reverse=True)
        
        return suggestions
    
    def get_category_intelligence_summary(self, user_id: int) -> Dict:
        """
        Get comprehensive category intelligence summary.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary with all category intelligence data
        
        Requirements: 18.1, 18.2, 18.3, 18.4, 18.5, 18.6
        """
        return {
            "category_averages": self.get_all_category_averages(user_id),
            "spending_ranges": self.get_all_spending_ranges(user_id),
            "spending_trends": self.get_all_category_trends(user_id),
            "frequent_merchants": self.get_all_frequent_merchants(user_id),
            "budget_suggestions": self.suggest_missing_budgets(user_id)
        }
