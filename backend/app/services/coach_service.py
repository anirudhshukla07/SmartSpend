"""
Coach Service Module

Generates personalized financial insights, warnings, and optimization tips.
Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8
"""

import logging
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional
from calendar import monthrange
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models import Expense, Budget, Anomaly
from app.services.budget_service import BudgetService
from app.services.prediction_service import PredictionService
from app.services.health_score_service import HealthScoreService
from app.services.recurring_service import RecurringService

logger = logging.getLogger(__name__)


class CoachService:
    """
    Service for generating AI coach insights and recommendations.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.budget_service = BudgetService(db)
        self.prediction_service = PredictionService(db)
        self.health_score_service = HealthScoreService(db)
        self.recurring_service = RecurringService(db)
    
    def generate_insights(self, user_id: int) -> Dict:
        """
        Generate comprehensive financial insights for a user.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary containing all insights
        
        Requirements: 6.1
        """
        logger.info(f"Generating insights for user {user_id}")
        
        insights = {
            "summary": self._generate_financial_summary(user_id),
            "warnings": [],
            "suggestions": [],
            "optimization_tips": []
        }
        
        # Generate spending increase warnings
        spending_warnings = self._generate_spending_warnings(user_id)
        insights["warnings"].extend(spending_warnings)
        
        # Generate budget warnings
        budget_warnings = self._generate_budget_warnings(user_id)
        insights["warnings"].extend(budget_warnings)
        
        # Generate optimization tips
        optimization_tips = self._generate_optimization_tips(user_id)
        insights["optimization_tips"].extend(optimization_tips)
        
        # Generate savings opportunities
        savings_suggestions = self._generate_savings_opportunities(user_id)
        insights["suggestions"].extend(savings_suggestions)
        
        # Add recurring expense insights
        recurring_insights = self._generate_recurring_insights(user_id)
        insights["suggestions"].extend(recurring_insights)
        
        # Add weekday vs weekend analysis
        weekday_insights = self._generate_weekday_weekend_insights(user_id)
        insights["optimization_tips"].extend(weekday_insights)
        
        logger.info(f"Generated {len(insights['warnings'])} warnings, {len(insights['suggestions'])} suggestions, {len(insights['optimization_tips'])} tips")
        
        return insights

    
    def _generate_financial_summary(self, user_id: int) -> Dict:
        """
        Generate summary of current financial situation.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary with financial summary
        
        Requirements: 6.2
        """
        today = date.today()
        current_month = today.month
        current_year = today.year
        first_day = date(current_year, current_month, 1)
        
        # Get current month spending
        current_month_expenses = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.expense_date >= first_day,
            Expense.expense_date <= today
        ).all()
        
        current_spending = sum(float(exp.amount or 0) for exp in current_month_expenses)
        
        # Get budget status
        budgets = self.budget_service.get_all_budgets_with_metrics(user_id)
        total_budget = sum(float(b["monthly_limit"]) for b in budgets)
        budget_used = sum(float(b["used_amount"]) for b in budgets)
        
        # Get health score
        health_score_data = self.health_score_service.calculate_health_score(user_id)
        health_score = health_score_data["total_score"]
        
        # Get anomaly count
        anomaly_count = self.db.query(Anomaly).join(Expense).filter(
            Expense.user_id == user_id,
            Anomaly.is_dismissed == False,
            Anomaly.is_acknowledged == False
        ).count()
        
        summary = {
            "current_month_spending": round(current_spending, 2),
            "total_budget": round(total_budget, 2),
            "budget_used": round(budget_used, 2),
            "health_score": round(health_score, 2),
            "anomaly_count": anomaly_count,
            "budget_count": len(budgets)
        }
        
        return summary
    
    def _generate_spending_warnings(self, user_id: int) -> List[Dict]:
        """
        Generate warnings for spending increases.
        
        Compares current period to previous period and warns if spending increased > 20%.
        
        Args:
            user_id: The user's ID
        
        Returns:
            List of warning dictionaries
        
        Requirements: 6.3
        """
        warnings = []
        today = date.today()
        current_month = today.month
        current_year = today.year
        
        # Get current month spending
        first_day_current = date(current_year, current_month, 1)
        current_month_expenses = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.expense_date >= first_day_current,
            Expense.expense_date <= today
        ).all()
        
        current_spending = sum(float(exp.amount or 0) for exp in current_month_expenses)
        
        # Get previous month spending
        if current_month == 1:
            prev_month = 12
            prev_year = current_year - 1
        else:
            prev_month = current_month - 1
            prev_year = current_year
        
        first_day_prev = date(prev_year, prev_month, 1)
        last_day_prev = date(prev_year, prev_month, monthrange(prev_year, prev_month)[1])
        
        prev_month_expenses = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.expense_date >= first_day_prev,
            Expense.expense_date <= last_day_prev
        ).all()
        
        prev_spending = sum(float(exp.amount or 0) for exp in prev_month_expenses)
        
        # Compare spending
        if prev_spending > 0:
            increase_percentage = ((current_spending - prev_spending) / prev_spending) * 100
            
            if increase_percentage > 20:
                warnings.append({
                    "type": "spending_increase",
                    "severity": "high" if increase_percentage > 50 else "medium",
                    "message": f"Your spending has increased by {increase_percentage:.1f}% compared to last month (${prev_spending:.2f} → ${current_spending:.2f})",
                    "current_spending": round(current_spending, 2),
                    "previous_spending": round(prev_spending, 2),
                    "increase_percentage": round(increase_percentage, 2)
                })
        
        return warnings
    
    def _generate_budget_warnings(self, user_id: int) -> List[Dict]:
        """
        Generate warnings for budgets close to limit.
        
        Args:
            user_id: The user's ID
        
        Returns:
            List of warning dictionaries
        
        Requirements: 6.4
        """
        warnings = []
        
        # Get all budget alerts
        budget_alerts = self.budget_service.get_all_budget_alerts(user_id)
        
        for alert in budget_alerts:
            warnings.append({
                "type": "budget_alert",
                "severity": alert["alert_type"],
                "message": alert["message"],
                "category": alert["category"],
                "percentage_used": alert["percentage_used"]
            })
        
        return warnings
    
    def _generate_optimization_tips(self, user_id: int) -> List[Dict]:
        """
        Generate optimization tips based on spending patterns.
        
        Analyzes time of day and day of week patterns.
        
        Args:
            user_id: The user's ID
        
        Returns:
            List of optimization tip dictionaries
        
        Requirements: 6.5
        """
        tips = []
        
        # Analyze time of day patterns
        expenses_with_time = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.time_of_day.isnot(None)
        ).all()
        
        if len(expenses_with_time) >= 10:
            # Count spending by hour
            hour_spending = {}
            for exp in expenses_with_time:
                hour = exp.time_of_day.hour
                if hour not in hour_spending:
                    hour_spending[hour] = 0.0
                hour_spending[hour] += float(exp.amount or 0)
            
            # Find peak spending hour
            if hour_spending:
                peak_hour = max(hour_spending, key=hour_spending.get)
                peak_amount = hour_spending[peak_hour]
                total_spending = sum(hour_spending.values())
                peak_percentage = (peak_amount / total_spending) * 100
                
                if peak_percentage > 30:
                    time_label = self._get_time_label(peak_hour)
                    tips.append({
                        "type": "time_pattern",
                        "message": f"Most of your spending ({peak_percentage:.1f}%) occurs {time_label}. Consider planning purchases during off-peak hours to avoid impulse buying.",
                        "peak_hour": peak_hour,
                        "peak_percentage": round(peak_percentage, 2)
                    })
        
        # Analyze day of week patterns
        expenses_with_date = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.expense_date.isnot(None)
        ).all()
        
        if len(expenses_with_date) >= 20:
            # Count spending by day of week
            day_spending = {i: 0.0 for i in range(7)}  # 0=Monday, 6=Sunday
            
            for exp in expenses_with_date:
                day_of_week = exp.expense_date.weekday()
                day_spending[day_of_week] += float(exp.amount or 0)
            
            # Find peak spending day
            peak_day = max(day_spending, key=day_spending.get)
            peak_day_amount = day_spending[peak_day]
            total_spending = sum(day_spending.values())
            
            if total_spending > 0:
                peak_day_percentage = (peak_day_amount / total_spending) * 100
                
                if peak_day_percentage > 25:
                    day_name = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][peak_day]
                    tips.append({
                        "type": "day_pattern",
                        "message": f"You spend the most on {day_name}s ({peak_day_percentage:.1f}% of total spending). Try to spread expenses more evenly throughout the week.",
                        "peak_day": day_name,
                        "peak_percentage": round(peak_day_percentage, 2)
                    })
        
        return tips
    
    def _get_time_label(self, hour: int) -> str:
        """
        Convert hour to readable time label.
        
        Args:
            hour: Hour (0-23)
        
        Returns:
            Time label string
        """
        if 5 <= hour < 12:
            return "in the morning"
        elif 12 <= hour < 17:
            return "in the afternoon"
        elif 17 <= hour < 21:
            return "in the evening"
        else:
            return "at night"
    
    def _generate_savings_opportunities(self, user_id: int) -> List[Dict]:
        """
        Identify categories with potential savings.
        
        Args:
            user_id: The user's ID
        
        Returns:
            List of savings opportunity dictionaries
        
        Requirements: 6.6
        """
        suggestions = []
        today = date.today()
        current_month = today.month
        current_year = today.year
        first_day = date(current_year, current_month, 1)
        
        # Get current month spending by category
        category_spending = self.db.query(
            Expense.category,
            func.sum(Expense.amount).label('total')
        ).filter(
            Expense.user_id == user_id,
            Expense.expense_date >= first_day,
            Expense.expense_date <= today,
            Expense.category.isnot(None)
        ).group_by(Expense.category).all()
        
        # Get budgets
        budgets = {b.category: b for b in self.db.query(Budget).filter(Budget.user_id == user_id).all()}
        
        for category, total in category_spending:
            total_float = float(total or 0)
            
            # Check if category has a budget
            if category in budgets:
                budget = budgets[category]
                budget_limit = float(budget.monthly_limit)
                percentage_used = (total_float / budget_limit) * 100 if budget_limit > 0 else 0
                
                # Suggest savings if close to budget
                if 70 <= percentage_used < 100:
                    remaining = budget_limit - total_float
                    suggestions.append({
                        "type": "budget_savings",
                        "category": category,
                        "message": f"You have ${remaining:.2f} left in your {category} budget. Consider reducing spending in this category to stay within budget.",
                        "current_spending": round(total_float, 2),
                        "budget_limit": round(budget_limit, 2),
                        "remaining": round(remaining, 2)
                    })
            else:
                # Suggest creating a budget for high-spending categories
                if total_float > 100:  # Arbitrary threshold
                    suggestions.append({
                        "type": "create_budget",
                        "category": category,
                        "message": f"You've spent ${total_float:.2f} on {category} this month. Consider setting a budget to control spending in this category.",
                        "current_spending": round(total_float, 2)
                    })
        
        return suggestions
    
    def _generate_recurring_insights(self, user_id: int) -> List[Dict]:
        """
        Generate insights about recurring expenses.
        
        Args:
            user_id: The user's ID
        
        Returns:
            List of recurring expense insight dictionaries
        
        Requirements: 6.7
        """
        insights = []
        
        # Get recurring expenses
        recurring_expenses = self.recurring_service.detect_recurring_expenses(user_id)
        
        if recurring_expenses:
            # Calculate total monthly cost
            total_monthly = 0.0
            for exp in recurring_expenses:
                freq = exp["frequency"]
                amount = exp["average_amount"]
                
                if freq == "weekly":
                    total_monthly += amount * 4.33
                elif freq == "monthly":
                    total_monthly += amount
                elif freq == "quarterly":
                    total_monthly += amount / 3
                elif freq == "yearly":
                    total_monthly += amount / 12
            
            insights.append({
                "type": "recurring_expenses",
                "message": f"You have {len(recurring_expenses)} recurring expenses totaling approximately ${total_monthly:.2f} per month. Review subscriptions and recurring charges for potential savings.",
                "recurring_count": len(recurring_expenses),
                "estimated_monthly_cost": round(total_monthly, 2)
            })
            
            # Highlight expensive recurring expenses
            expensive_recurring = [exp for exp in recurring_expenses if exp["average_amount"] > 50]
            if expensive_recurring:
                top_expense = max(expensive_recurring, key=lambda x: x["average_amount"])
                insights.append({
                    "type": "expensive_recurring",
                    "message": f"Your most expensive recurring expense is {top_expense['merchant']} at ${top_expense['average_amount']:.2f} {top_expense['frequency']}. Consider if this expense is necessary.",
                    "merchant": top_expense["merchant"],
                    "amount": top_expense["average_amount"],
                    "frequency": top_expense["frequency"]
                })
        
        return insights
    
    def _generate_weekday_weekend_insights(self, user_id: int) -> List[Dict]:
        """
        Compare weekday vs weekend spending patterns.
        
        Args:
            user_id: The user's ID
        
        Returns:
            List of weekday/weekend insight dictionaries
        
        Requirements: 6.8
        """
        insights = []
        
        # Get last 30 days of expenses
        thirty_days_ago = date.today() - timedelta(days=30)
        
        expenses = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.expense_date >= thirty_days_ago,
            Expense.expense_date <= date.today()
        ).all()
        
        if len(expenses) < 10:
            return insights
        
        # Separate weekday and weekend spending
        weekday_spending = 0.0
        weekend_spending = 0.0
        weekday_count = 0
        weekend_count = 0
        
        for exp in expenses:
            amount = float(exp.amount or 0)
            day_of_week = exp.expense_date.weekday()
            
            if day_of_week >= 5:  # Saturday=5, Sunday=6
                weekend_spending += amount
                weekend_count += 1
            else:
                weekday_spending += amount
                weekday_count += 1
        
        # Calculate averages
        if weekday_count > 0 and weekend_count > 0:
            weekday_avg = weekday_spending / weekday_count
            weekend_avg = weekend_spending / weekend_count
            
            # Compare patterns
            if weekend_avg > weekday_avg * 1.5:
                insights.append({
                    "type": "weekend_spending",
                    "message": f"You spend significantly more on weekends (${weekend_avg:.2f} per day) compared to weekdays (${weekday_avg:.2f} per day). Plan weekend activities to reduce impulse spending.",
                    "weekday_average": round(weekday_avg, 2),
                    "weekend_average": round(weekend_avg, 2)
                })
            elif weekday_avg > weekend_avg * 1.5:
                insights.append({
                    "type": "weekday_spending",
                    "message": f"You spend more on weekdays (${weekday_avg:.2f} per day) compared to weekends (${weekend_avg:.2f} per day). Consider meal prepping or packing lunch to reduce weekday expenses.",
                    "weekday_average": round(weekday_avg, 2),
                    "weekend_average": round(weekend_avg, 2)
                })
        
        return insights


def generate_insights(user_id: int, db: Session) -> Dict:
    """
    Generate comprehensive financial insights for a user.
    
    Args:
        user_id: The user's ID
        db: Database session
    
    Returns:
        Dictionary containing all insights
    
    Requirements: 6.1
    """
    service = CoachService(db)
    return service.generate_insights(user_id)
