"""
Prediction Service Module

Handles spending predictions and forecasting based on historical data.
Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.8, 17.1, 17.2, 17.3, 17.4, 17.5, 17.6, 17.7
"""

import logging
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional
from calendar import monthrange
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models import Expense, Budget

logger = logging.getLogger(__name__)


class PredictionService:
    """
    Service for predicting future spending based on historical data.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def calculate_predictions(self, user_id: int) -> Dict:
        """
        Calculate all spending predictions for a user.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary containing all prediction data
        
        Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6
        """
        # Get month-end prediction
        month_end_prediction = self._calculate_month_end_prediction(user_id)
        
        # Get category-level predictions
        category_predictions = self._calculate_category_predictions(user_id)
        
        # Get weekly prediction
        weekly_prediction = self._calculate_weekly_prediction(user_id)
        
        # Calculate prediction confidence
        confidence = self._calculate_prediction_confidence(user_id)
        
        return {
            "month_end_prediction": month_end_prediction,
            "category_predictions": category_predictions,
            "weekly_prediction": weekly_prediction,
            "confidence": confidence
        }
    
    def _calculate_month_end_prediction(self, user_id: int) -> Dict:
        """
        Calculate month-end spending prediction.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary with month-end prediction data
        
        Requirements: 4.1, 4.2, 4.3
        """
        today = date.today()
        current_month = today.month
        current_year = today.year
        
        # Get first and last day of current month
        first_day = date(current_year, current_month, 1)
        last_day_num = monthrange(current_year, current_month)[1]
        last_day = date(current_year, current_month, last_day_num)
        
        # Calculate days in month and days remaining
        days_elapsed = today.day
        days_remaining = last_day_num - today.day
        
        # Get current month spending
        current_month_expenses = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.expense_date >= first_day,
            Expense.expense_date <= today
        ).all()
        
        # Calculate current month total spending
        current_month_total = sum(float(exp.amount or 0) for exp in current_month_expenses)
        
        # Calculate average daily spending
        if days_elapsed > 0:
            average_daily_spending = current_month_total / days_elapsed
        else:
            average_daily_spending = 0.0
        
        # Predict month-end total
        month_end_total = current_month_total + (average_daily_spending * days_remaining)
        
        logger.info(f"Month-end prediction for user {user_id}: current={current_month_total:.2f}, predicted={month_end_total:.2f}")
        
        return {
            "current_month_total": round(current_month_total, 2),
            "average_daily_spending": round(average_daily_spending, 2),
            "days_remaining": days_remaining,
            "month_end_total": round(month_end_total, 2)
        }
    
    def _calculate_category_predictions(self, user_id: int) -> Dict:
        """
        Calculate category-level predictions.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary with category prediction data
        
        Requirements: 4.4, 4.5
        """
        today = date.today()
        current_month = today.month
        current_year = today.year
        
        # Get first day of current month
        first_day = date(current_year, current_month, 1)
        last_day_num = monthrange(current_year, current_month)[1]
        
        # Calculate days elapsed and remaining
        days_elapsed = today.day
        days_remaining = last_day_num - today.day
        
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
        
        # Calculate spending pace for each category
        category_paces = []
        for category, total in category_spending:
            total_float = float(total or 0)
            if days_elapsed > 0:
                daily_pace = total_float / days_elapsed
                projected_month_end = total_float + (daily_pace * days_remaining)
            else:
                daily_pace = 0.0
                projected_month_end = 0.0
            
            category_paces.append({
                "category": category,
                "current_spending": round(total_float, 2),
                "daily_pace": round(daily_pace, 2),
                "projected_month_end": round(projected_month_end, 2)
            })
        
        # Identify category with highest spending pace
        highest_pace_category = None
        if category_paces:
            highest_pace_category = max(category_paces, key=lambda x: x["daily_pace"])
        
        # Get user budgets
        budgets = self.db.query(Budget).filter(Budget.user_id == user_id).all()
        
        # Predict which categories will exceed budgets
        categories_exceeding_budget = []
        for pace_data in category_paces:
            category = pace_data["category"]
            projected = pace_data["projected_month_end"]
            
            # Find matching budget
            budget = next((b for b in budgets if b.category == category), None)
            if budget:
                budget_limit = float(budget.monthly_limit)
                if projected > budget_limit:
                    categories_exceeding_budget.append({
                        "category": category,
                        "projected_spending": projected,
                        "budget_limit": budget_limit,
                        "excess_amount": round(projected - budget_limit, 2)
                    })
        
        logger.info(f"Category predictions for user {user_id}: {len(categories_exceeding_budget)} categories may exceed budget")
        
        return {
            "category_paces": category_paces,
            "highest_pace_category": highest_pace_category,
            "categories_exceeding_budget": categories_exceeding_budget
        }
    
    def _calculate_weekly_prediction(self, user_id: int) -> Dict:
        """
        Calculate next week spending prediction.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary with weekly prediction data
        
        Requirements: 4.6
        """
        today = date.today()
        
        # Calculate date range for last 7 days
        seven_days_ago = today - timedelta(days=7)
        
        # Get last 7 days spending
        last_week_expenses = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.expense_date >= seven_days_ago,
            Expense.expense_date <= today
        ).all()
        
        # Calculate last 7 days total
        last_week_total = sum(float(exp.amount or 0) for exp in last_week_expenses)
        
        # Calculate average daily spending for last 7 days
        last_7_days_average = last_week_total / 7 if last_week_total > 0 else 0.0
        
        # Predict next week spending (7 days * average)
        next_week_estimated_spend = last_7_days_average * 7
        
        logger.info(f"Weekly prediction for user {user_id}: last_week={last_week_total:.2f}, next_week={next_week_estimated_spend:.2f}")
        
        return {
            "last_7_days_total": round(last_week_total, 2),
            "last_7_days_average": round(last_7_days_average, 2),
            "next_week_estimated_spend": round(next_week_estimated_spend, 2)
        }
    
    def _calculate_prediction_confidence(self, user_id: int) -> Dict:
        """
        Calculate prediction confidence based on data availability.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary with confidence level and data availability
        
        Requirements: 17.1, 17.2, 17.3, 17.4, 17.5
        """
        today = date.today()
        
        # Get all expenses for the user
        all_expenses = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.expense_date.isnot(None)
        ).order_by(Expense.expense_date.asc()).all()
        
        if not all_expenses:
            return {
                "confidence_level": "low",
                "days_of_data": 0,
                "reason": "No expense data available"
            }
        
        # Calculate days of data available
        first_expense_date = all_expenses[0].expense_date
        days_of_data = (today - first_expense_date).days + 1
        
        # Determine confidence level based on data availability
        if days_of_data < 7:
            confidence_level = "low"
            reason = "Less than 7 days of data available"
        elif days_of_data <= 14:
            confidence_level = "medium"
            reason = "7-14 days of data available"
        else:
            confidence_level = "high"
            reason = "More than 14 days of data available"
        
        logger.info(f"Prediction confidence for user {user_id}: {confidence_level} ({days_of_data} days of data)")
        
        return {
            "confidence_level": confidence_level,
            "days_of_data": days_of_data,
            "reason": reason
        }
    
    def store_prediction(self, user_id: int, prediction_type: str, predicted_amount: float, category: Optional[str] = None) -> None:
        """
        Store a prediction for future accuracy tracking.
        
        Args:
            user_id: The user's ID
            prediction_type: Type of prediction (month_end, weekly, category)
            predicted_amount: The predicted amount
            category: Optional category for category-specific predictions
        
        Requirements: 17.6
        """
        from app.models import Prediction
        
        prediction = Prediction(
            user_id=user_id,
            prediction_date=date.today(),
            prediction_type=prediction_type,
            predicted_amount=Decimal(str(predicted_amount)),
            category=category
        )
        
        self.db.add(prediction)
        self.db.commit()
        
        logger.info(f"Stored {prediction_type} prediction for user {user_id}: {predicted_amount}")
    
    def update_prediction_accuracy(self, user_id: int) -> int:
        """
        Update prediction accuracy by comparing past predictions to actual spending.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Number of predictions updated
        
        Requirements: 17.6, 17.7
        """
        from app.models import Prediction
        
        today = date.today()
        
        # Get predictions that haven't been evaluated yet
        pending_predictions = self.db.query(Prediction).filter(
            Prediction.user_id == user_id,
            Prediction.actual_amount.is_(None),
            Prediction.prediction_date < today
        ).all()
        
        updated_count = 0
        
        for prediction in pending_predictions:
            actual_amount = None
            
            if prediction.prediction_type == "month_end":
                # Check if the month has ended
                pred_month = prediction.prediction_date.month
                pred_year = prediction.prediction_date.year
                
                # Get last day of prediction month
                last_day_num = monthrange(pred_year, pred_month)[1]
                last_day = date(pred_year, pred_month, last_day_num)
                
                if today > last_day:
                    # Month has ended, calculate actual spending
                    first_day = date(pred_year, pred_month, 1)
                    month_expenses = self.db.query(Expense).filter(
                        Expense.user_id == user_id,
                        Expense.expense_date >= first_day,
                        Expense.expense_date <= last_day
                    ).all()
                    
                    actual_amount = sum(float(exp.amount or 0) for exp in month_expenses)
            
            elif prediction.prediction_type == "weekly":
                # Check if 7 days have passed
                week_end = prediction.prediction_date + timedelta(days=7)
                
                if today >= week_end:
                    # Week has ended, calculate actual spending
                    week_expenses = self.db.query(Expense).filter(
                        Expense.user_id == user_id,
                        Expense.expense_date > prediction.prediction_date,
                        Expense.expense_date <= week_end
                    ).all()
                    
                    actual_amount = sum(float(exp.amount or 0) for exp in week_expenses)
            
            elif prediction.prediction_type == "category" and prediction.category:
                # Check if the month has ended for category prediction
                pred_month = prediction.prediction_date.month
                pred_year = prediction.prediction_date.year
                
                last_day_num = monthrange(pred_year, pred_month)[1]
                last_day = date(pred_year, pred_month, last_day_num)
                
                if today > last_day:
                    # Month has ended, calculate actual category spending
                    first_day = date(pred_year, pred_month, 1)
                    category_expenses = self.db.query(Expense).filter(
                        Expense.user_id == user_id,
                        Expense.category == prediction.category,
                        Expense.expense_date >= first_day,
                        Expense.expense_date <= last_day
                    ).all()
                    
                    actual_amount = sum(float(exp.amount or 0) for exp in category_expenses)
            
            # Update prediction if actual amount is available
            if actual_amount is not None:
                prediction.actual_amount = Decimal(str(actual_amount))
                
                # Calculate error metrics
                predicted = float(prediction.predicted_amount)
                error = actual_amount - predicted
                prediction.error_amount = Decimal(str(error))
                
                if predicted > 0:
                    error_percentage = (error / predicted) * 100
                    prediction.error_percentage = Decimal(str(round(error_percentage, 2)))
                
                updated_count += 1
        
        if updated_count > 0:
            self.db.commit()
            logger.info(f"Updated {updated_count} predictions for user {user_id}")
        
        return updated_count
    
    def get_prediction_accuracy_metrics(self, user_id: int) -> Dict:
        """
        Calculate prediction accuracy metrics.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary with accuracy metrics
        
        Requirements: 17.7
        """
        from app.models import Prediction
        
        # Get all evaluated predictions
        evaluated_predictions = self.db.query(Prediction).filter(
            Prediction.user_id == user_id,
            Prediction.actual_amount.isnot(None)
        ).all()
        
        if not evaluated_predictions:
            return {
                "total_predictions": 0,
                "average_error_percentage": 0.0,
                "accuracy_rate": 0.0
            }
        
        # Calculate average error percentage
        total_error = sum(abs(float(p.error_percentage or 0)) for p in evaluated_predictions)
        average_error_percentage = total_error / len(evaluated_predictions)
        
        # Calculate accuracy rate (predictions within 10% error)
        accurate_predictions = sum(1 for p in evaluated_predictions if abs(float(p.error_percentage or 0)) <= 10)
        accuracy_rate = (accurate_predictions / len(evaluated_predictions)) * 100
        
        return {
            "total_predictions": len(evaluated_predictions),
            "average_error_percentage": round(average_error_percentage, 2),
            "accuracy_rate": round(accuracy_rate, 2)
        }


def calculate_predictions(user_id: int, db: Session) -> Dict:
    """
    Calculate all spending predictions for a user.
    
    Args:
        user_id: The user's ID
        db: Database session
    
    Returns:
        Dictionary containing all prediction data
    
    Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6
    """
    service = PredictionService(db)
    return service.calculate_predictions(user_id)
