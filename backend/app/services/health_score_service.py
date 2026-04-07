"""
Health Score Service Module

Computes financial health score (0-100) based on five components:
- Budget adherence (25 points)
- Category balance (20 points)
- Spending stability (20 points)
- Savings potential (20 points)
- Anomaly control (15 points)

Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8, 5.9, 5.10
"""

import logging
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional
from calendar import monthrange
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models import Expense, Budget, Anomaly, HealthScore
from app.services.prediction_service import PredictionService

logger = logging.getLogger(__name__)


class HealthScoreService:
    """
    Service for calculating and managing financial health scores.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.prediction_service = PredictionService(db)
    
    def calculate_health_score(self, user_id: int) -> Dict:
        """
        Calculate the complete financial health score for a user.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary containing total score and component breakdown
        
        Requirements: 5.1
        """
        logger.info(f"Calculating health score for user {user_id}")
        
        # Calculate each component
        budget_adherence = self._calculate_budget_adherence(user_id)
        category_balance = self._calculate_category_balance(user_id)
        spending_stability = self._calculate_spending_stability(user_id)
        savings_potential = self._calculate_savings_potential(user_id)
        anomaly_control = self._calculate_anomaly_control(user_id)
        
        # Calculate total score
        total_score = (
            budget_adherence +
            category_balance +
            spending_stability +
            savings_potential +
            anomaly_control
        )
        
        result = {
            "total_score": round(total_score, 2),
            "budget_adherence_score": round(budget_adherence, 2),
            "category_balance_score": round(category_balance, 2),
            "spending_stability_score": round(spending_stability, 2),
            "savings_potential_score": round(savings_potential, 2),
            "anomaly_control_score": round(anomaly_control, 2),
            "score_date": date.today()
        }
        
        logger.info(f"Health score for user {user_id}: {total_score:.2f}/100")
        
        return result

    
    def _calculate_budget_adherence(self, user_id: int) -> float:
        """
        Calculate budget adherence component (25 points).
        
        Score = (budgets_not_exceeded / total_budgets) * 25
        
        Args:
            user_id: The user's ID
        
        Returns:
            Budget adherence score (0-25)
        
        Requirements: 5.2
        """
        # Get all budgets for the user
        budgets = self.db.query(Budget).filter(Budget.user_id == user_id).all()
        
        if not budgets:
            # No budgets defined, return neutral score
            return 12.5
        
        # Count budgets not exceeded
        budgets_not_exceeded = 0
        for budget in budgets:
            if budget.used_amount <= budget.monthly_limit:
                budgets_not_exceeded += 1
        
        # Calculate score
        score = (budgets_not_exceeded / len(budgets)) * 25
        
        logger.debug(f"Budget adherence: {budgets_not_exceeded}/{len(budgets)} budgets not exceeded = {score:.2f}/25")
        
        return score
    
    def _calculate_category_balance(self, user_id: int) -> float:
        """
        Calculate category balance component (20 points).
        
        Measures evenness of spending distribution across categories.
        Lower variance = higher score.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Category balance score (0-20)
        
        Requirements: 5.3
        """
        today = date.today()
        current_month = today.month
        current_year = today.year
        
        # Get first day of current month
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
        
        if len(category_spending) < 2:
            # Not enough categories to measure balance
            return 10.0
        
        # Extract spending amounts
        amounts = [float(total) for _, total in category_spending]
        
        # Calculate coefficient of variation (CV)
        # CV = standard_deviation / mean
        mean = sum(amounts) / len(amounts)
        
        if mean == 0:
            return 20.0
        
        variance = sum((x - mean) ** 2 for x in amounts) / len(amounts)
        std_dev = variance ** 0.5
        cv = std_dev / mean
        
        # Convert CV to score (lower CV = higher score)
        # CV of 0 = 20 points, CV of 2+ = 0 points
        score = max(0, 20 - (cv * 10))
        
        logger.debug(f"Category balance: CV={cv:.2f}, score={score:.2f}/20")
        
        return score
    
    def _calculate_spending_stability(self, user_id: int) -> float:
        """
        Calculate spending stability component (20 points).
        
        Measures variance in daily spending. Lower variance = higher score.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Spending stability score (0-20)
        
        Requirements: 5.4
        """
        # Get last 30 days of expenses
        thirty_days_ago = date.today() - timedelta(days=30)
        
        expenses = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.expense_date >= thirty_days_ago,
            Expense.expense_date <= date.today()
        ).all()
        
        if len(expenses) < 5:
            # Not enough data
            return 10.0
        
        # Group expenses by day
        daily_spending = {}
        for expense in expenses:
            day = expense.expense_date
            if day not in daily_spending:
                daily_spending[day] = 0.0
            daily_spending[day] += float(expense.amount or 0)
        
        # Fill in days with no spending as 0
        current_date = thirty_days_ago
        while current_date <= date.today():
            if current_date not in daily_spending:
                daily_spending[current_date] = 0.0
            current_date += timedelta(days=1)
        
        # Calculate variance in daily spending
        daily_amounts = list(daily_spending.values())
        mean = sum(daily_amounts) / len(daily_amounts)
        
        if mean == 0:
            return 20.0
        
        variance = sum((x - mean) ** 2 for x in daily_amounts) / len(daily_amounts)
        std_dev = variance ** 0.5
        cv = std_dev / mean
        
        # Convert CV to score (lower CV = higher score)
        # CV of 0 = 20 points, CV of 3+ = 0 points
        score = max(0, 20 - (cv * 6.67))
        
        logger.debug(f"Spending stability: CV={cv:.2f}, score={score:.2f}/20")
        
        return score
    
    def _calculate_savings_potential(self, user_id: int) -> float:
        """
        Calculate savings potential component (20 points).
        
        Compares actual spending to predicted spending.
        Score higher if spending below predictions.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Savings potential score (0-20)
        
        Requirements: 5.5
        """
        # Get month-end prediction
        predictions = self.prediction_service.calculate_predictions(user_id)
        month_end_data = predictions.get("month_end_prediction", {})
        
        current_month_total = month_end_data.get("current_month_total", 0)
        predicted_month_end = month_end_data.get("month_end_total", 0)
        
        if predicted_month_end == 0:
            # No prediction available
            return 10.0
        
        # Calculate spending ratio
        # If current spending is on track to be less than predicted, score higher
        today = date.today()
        days_in_month = monthrange(today.year, today.month)[1]
        days_elapsed = today.day
        
        # Calculate expected spending at this point in the month
        expected_spending = (predicted_month_end / days_in_month) * days_elapsed
        
        if expected_spending == 0:
            return 10.0
        
        # Calculate ratio
        spending_ratio = current_month_total / expected_spending
        
        # Score based on ratio
        # ratio < 0.8 = 20 points (spending well below prediction)
        # ratio = 1.0 = 10 points (on track)
        # ratio > 1.2 = 0 points (spending above prediction)
        if spending_ratio <= 0.8:
            score = 20.0
        elif spending_ratio <= 1.0:
            # Linear interpolation between 20 and 10
            score = 20 - ((spending_ratio - 0.8) / 0.2) * 10
        elif spending_ratio <= 1.2:
            # Linear interpolation between 10 and 0
            score = 10 - ((spending_ratio - 1.0) / 0.2) * 10
        else:
            score = 0.0
        
        logger.debug(f"Savings potential: ratio={spending_ratio:.2f}, score={score:.2f}/20")
        
        return score
    
    def _calculate_anomaly_control(self, user_id: int) -> float:
        """
        Calculate anomaly control component (15 points).
        
        Counts anomalies in last 30 days. Fewer anomalies = higher score.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Anomaly control score (0-15)
        
        Requirements: 5.6
        """
        # Get anomalies in last 30 days
        thirty_days_ago = date.today() - timedelta(days=30)
        
        anomaly_count = self.db.query(Anomaly).join(Expense).filter(
            Expense.user_id == user_id,
            Expense.expense_date >= thirty_days_ago,
            Expense.expense_date <= date.today(),
            Anomaly.is_dismissed == False
        ).count()
        
        # Score based on anomaly count
        # 0 anomalies = 15 points
        # 1-2 anomalies = 12 points
        # 3-5 anomalies = 8 points
        # 6-10 anomalies = 4 points
        # 10+ anomalies = 0 points
        if anomaly_count == 0:
            score = 15.0
        elif anomaly_count <= 2:
            score = 12.0
        elif anomaly_count <= 5:
            score = 8.0
        elif anomaly_count <= 10:
            score = 4.0
        else:
            score = 0.0
        
        logger.debug(f"Anomaly control: {anomaly_count} anomalies, score={score:.2f}/15")
        
        return score

    
    def store_health_score(self, user_id: int, score_data: Dict) -> HealthScore:
        """
        Store a health score in the database.
        
        Args:
            user_id: The user's ID
            score_data: Dictionary containing score components
        
        Returns:
            Created HealthScore object
        
        Requirements: 5.7
        """
        health_score = HealthScore(
            user_id=user_id,
            score_date=score_data["score_date"],
            total_score=Decimal(str(score_data["total_score"])),
            budget_adherence_score=Decimal(str(score_data["budget_adherence_score"])),
            category_balance_score=Decimal(str(score_data["category_balance_score"])),
            spending_stability_score=Decimal(str(score_data["spending_stability_score"])),
            savings_potential_score=Decimal(str(score_data["savings_potential_score"])),
            anomaly_control_score=Decimal(str(score_data["anomaly_control_score"]))
        )
        
        self.db.add(health_score)
        self.db.commit()
        self.db.refresh(health_score)
        
        logger.info(f"Stored health score for user {user_id}: {score_data['total_score']:.2f}")
        
        return health_score
    
    def get_score_trends(self, user_id: int) -> Dict:
        """
        Get health score trends over time (weekly, monthly).
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary containing trend data
        
        Requirements: 5.9
        """
        today = date.today()
        
        # Get weekly trend (last 7 days)
        seven_days_ago = today - timedelta(days=7)
        weekly_scores = self.db.query(HealthScore).filter(
            HealthScore.user_id == user_id,
            HealthScore.score_date >= seven_days_ago,
            HealthScore.score_date <= today
        ).order_by(HealthScore.score_date.asc()).all()
        
        # Get monthly trend (last 30 days)
        thirty_days_ago = today - timedelta(days=30)
        monthly_scores = self.db.query(HealthScore).filter(
            HealthScore.user_id == user_id,
            HealthScore.score_date >= thirty_days_ago,
            HealthScore.score_date <= today
        ).order_by(HealthScore.score_date.asc()).all()
        
        # Format weekly trend
        weekly_trend = [
            {
                "date": str(score.score_date),
                "total_score": float(score.total_score)
            }
            for score in weekly_scores
        ]
        
        # Format monthly trend
        monthly_trend = [
            {
                "date": str(score.score_date),
                "total_score": float(score.total_score)
            }
            for score in monthly_scores
        ]
        
        # Calculate trend direction
        weekly_direction = self._calculate_trend_direction(weekly_scores)
        monthly_direction = self._calculate_trend_direction(monthly_scores)
        
        return {
            "weekly_trend": weekly_trend,
            "monthly_trend": monthly_trend,
            "weekly_direction": weekly_direction,
            "monthly_direction": monthly_direction
        }
    
    def _calculate_trend_direction(self, scores: List[HealthScore]) -> str:
        """
        Calculate trend direction from a list of scores.
        
        Args:
            scores: List of HealthScore objects
        
        Returns:
            "up", "down", or "stable"
        """
        if len(scores) < 2:
            return "stable"
        
        first_score = float(scores[0].total_score)
        last_score = float(scores[-1].total_score)
        
        difference = last_score - first_score
        
        if difference > 5:
            return "up"
        elif difference < -5:
            return "down"
        else:
            return "stable"
    
    def get_latest_score(self, user_id: int) -> Optional[Dict]:
        """
        Get the most recent health score for a user.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary with score data or None if no scores exist
        
        Requirements: 5.8
        """
        latest_score = self.db.query(HealthScore).filter(
            HealthScore.user_id == user_id
        ).order_by(HealthScore.score_date.desc()).first()
        
        if not latest_score:
            return None
        
        return {
            "total_score": float(latest_score.total_score),
            "budget_adherence_score": float(latest_score.budget_adherence_score),
            "category_balance_score": float(latest_score.category_balance_score),
            "spending_stability_score": float(latest_score.spending_stability_score),
            "savings_potential_score": float(latest_score.savings_potential_score),
            "anomaly_control_score": float(latest_score.anomaly_control_score),
            "score_date": str(latest_score.score_date)
        }
    
    def should_generate_warning(self, score: float) -> bool:
        """
        Check if a warning should be generated for a low score.
        
        Args:
            score: The total health score
        
        Returns:
            True if score is below 50, False otherwise
        
        Requirements: 5.10
        """
        return score < 50
    
    def recalculate_daily_score(self, user_id: int) -> Dict:
        """
        Recalculate and store the health score for a user.
        Should be called daily or when significant changes occur.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary containing the calculated score
        
        Requirements: 5.7
        """
        # Calculate the score
        score_data = self.calculate_health_score(user_id)
        
        # Check if a score already exists for today
        today = date.today()
        existing_score = self.db.query(HealthScore).filter(
            HealthScore.user_id == user_id,
            HealthScore.score_date == today
        ).first()
        
        if existing_score:
            # Update existing score
            existing_score.total_score = Decimal(str(score_data["total_score"]))
            existing_score.budget_adherence_score = Decimal(str(score_data["budget_adherence_score"]))
            existing_score.category_balance_score = Decimal(str(score_data["category_balance_score"]))
            existing_score.spending_stability_score = Decimal(str(score_data["spending_stability_score"]))
            existing_score.savings_potential_score = Decimal(str(score_data["savings_potential_score"]))
            existing_score.anomaly_control_score = Decimal(str(score_data["anomaly_control_score"]))
            self.db.commit()
            logger.info(f"Updated health score for user {user_id} for {today}")
        else:
            # Store new score
            self.store_health_score(user_id, score_data)
        
        return score_data


def calculate_health_score(user_id: int, db: Session) -> Dict:
    """
    Calculate the financial health score for a user.
    
    Args:
        user_id: The user's ID
        db: Database session
    
    Returns:
        Dictionary containing total score and component breakdown
    
    Requirements: 5.1
    """
    service = HealthScoreService(db)
    return service.calculate_health_score(user_id)
