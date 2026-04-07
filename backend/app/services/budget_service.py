from sqlalchemy.orm import Session
from app.models import Budget, Expense
from decimal import Decimal
from datetime import date, datetime
from typing import Optional, Dict, List
from calendar import monthrange

class BudgetService:
    """
    Service for tracking budget usage and calculating budget metrics.
    Requirements: 2.3, 2.4, 2.5
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def update_budget_usage(self, user_id: int, category: str, amount: Decimal) -> Optional[Budget]:
        """
        Update the used_amount for a budget when a new expense is added.
        
        Args:
            user_id: The user's ID
            category: The expense category
            amount: The expense amount to add to used_amount
        
        Returns:
            Updated Budget object or None if no budget exists for this category
        
        Requirements: 2.3
        """
        # Find the budget for this user and category
        budget = self.db.query(Budget).filter(
            Budget.user_id == user_id,
            Budget.category == category
        ).first()
        
        if not budget:
            return None
        
        # Update used_amount (convert to Decimal for consistency)
        from decimal import Decimal
        budget.used_amount = budget.used_amount + Decimal(str(amount))
        self.db.commit()
        self.db.refresh(budget)
        
        return budget
    
    def get_budget_metrics(self, budget: Budget) -> Dict:
        """
        Calculate budget metrics including remaining_amount and percentage_used.
        
        Args:
            budget: Budget object
        
        Returns:
            Dictionary with remaining_amount and percentage_used
        
        Requirements: 2.4, 2.5
        """
        # Calculate remaining_amount
        remaining_amount = budget.monthly_limit - budget.used_amount
        
        # Calculate percentage_used
        if budget.monthly_limit > 0:
            percentage_used = (float(budget.used_amount) / float(budget.monthly_limit)) * 100
        else:
            percentage_used = 0.0
        
        return {
            "remaining_amount": remaining_amount,
            "percentage_used": round(percentage_used, 2)
        }
    
    def get_all_budgets_with_metrics(self, user_id: int) -> list:
        """
        Get all budgets for a user with calculated metrics.
        
        Args:
            user_id: The user's ID
        
        Returns:
            List of budget dictionaries with metrics
        
        Requirements: 2.4, 2.5
        """
        budgets = self.db.query(Budget).filter(Budget.user_id == user_id).all()
        
        result = []
        for budget in budgets:
            metrics = self.get_budget_metrics(budget)
            budget_dict = {
                "id": budget.id,
                "user_id": budget.user_id,
                "category": budget.category,
                "monthly_limit": budget.monthly_limit,
                "start_date": budget.start_date,
                "used_amount": budget.used_amount,
                "remaining_amount": metrics["remaining_amount"],
                "percentage_used": metrics["percentage_used"],
                "created_at": budget.created_at,
                "updated_at": budget.updated_at
            }
            result.append(budget_dict)
        
        return result

    def generate_budget_alerts(self, budget: Budget) -> List[Dict]:
        """
        Generate alerts for a budget based on percentage_used.
        
        Args:
            budget: Budget object
        
        Returns:
            List of alert dictionaries
        
        Requirements: 2.6, 2.7
        """
        metrics = self.get_budget_metrics(budget)
        percentage_used = metrics["percentage_used"]
        alerts = []
        
        # Generate critical alert when percentage_used > 100%
        if percentage_used > 100:
            alerts.append({
                "budget_id": budget.id,
                "category": budget.category,
                "alert_type": "critical",
                "percentage_used": percentage_used,
                "message": f"Budget exceeded! You've spent {percentage_used:.1f}% of your {budget.category} budget."
            })
        # Generate warning when percentage_used > 80%
        elif percentage_used > 80:
            alerts.append({
                "budget_id": budget.id,
                "category": budget.category,
                "alert_type": "warning",
                "percentage_used": percentage_used,
                "message": f"Budget warning! You've used {percentage_used:.1f}% of your {budget.category} budget."
            })
        
        return alerts
    
    def get_all_budget_alerts(self, user_id: int) -> List[Dict]:
        """
        Get all budget alerts for a user.
        
        Args:
            user_id: The user's ID
        
        Returns:
            List of all alerts across all budgets
        
        Requirements: 2.6, 2.7
        """
        budgets = self.db.query(Budget).filter(Budget.user_id == user_id).all()
        
        all_alerts = []
        for budget in budgets:
            alerts = self.generate_budget_alerts(budget)
            all_alerts.extend(alerts)
        
        return all_alerts

    def calculate_budget_projection(self, budget: Budget, user_id: int) -> Dict:
        """
        Calculate projected month-end usage for a budget.
        
        Args:
            budget: Budget object
            user_id: The user's ID
        
        Returns:
            Dictionary with projection data
        
        Requirements: 2.8
        """
        today = date.today()
        current_month = today.month
        current_year = today.year
        
        # Get first and last day of current month
        first_day = date(current_year, current_month, 1)
        last_day_num = monthrange(current_year, current_month)[1]
        last_day = date(current_year, current_month, last_day_num)
        
        # Calculate days in month and days remaining
        days_in_month = last_day_num
        days_elapsed = today.day
        days_remaining = last_day_num - today.day
        
        # Get current month spending for this category
        current_spending = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.category == budget.category,
            Expense.expense_date >= first_day,
            Expense.expense_date <= today
        ).all()
        
        total_spent = sum(float(exp.amount or 0) for exp in current_spending)
        
        # Calculate average daily spending
        if days_elapsed > 0:
            daily_average = total_spent / days_elapsed
        else:
            daily_average = 0.0
        
        # Project month-end usage
        projected_month_end = total_spent + (daily_average * days_remaining)
        
        return {
            "current_spending": round(total_spent, 2),
            "daily_average": round(daily_average, 2),
            "days_remaining": days_remaining,
            "projected_month_end_usage": round(projected_month_end, 2)
        }

    def reset_monthly_budgets(self, user_id: Optional[int] = None) -> int:
        """
        Reset used_amount to 0 for budgets at the start of a new month.
        Can be triggered via cron job or on-demand.
        
        Args:
            user_id: Optional user ID to reset budgets for specific user.
                     If None, resets all budgets.
        
        Returns:
            Number of budgets reset
        
        Requirements: 2.9
        """
        query = self.db.query(Budget)
        
        if user_id is not None:
            query = query.filter(Budget.user_id == user_id)
        
        budgets = query.all()
        
        count = 0
        for budget in budgets:
            budget.used_amount = Decimal('0.0')
            count += 1
        
        self.db.commit()
        
        return count
    
    def should_reset_budget(self, budget: Budget) -> bool:
        """
        Check if a budget should be reset based on start_date.
        
        Args:
            budget: Budget object
        
        Returns:
            True if budget should be reset, False otherwise
        
        Requirements: 2.9
        """
        today = date.today()
        
        # Check if we're in a new month since start_date
        if budget.start_date.month != today.month or budget.start_date.year != today.year:
            return True
        
        return False
