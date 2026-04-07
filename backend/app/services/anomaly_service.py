"""
Anomaly Detection Service Module

Identifies unusual spending patterns based on amount, timing, and merchant analysis.
Requirements: 3.1-3.9, 11.1-11.7
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models import Expense, Anomaly

logger = logging.getLogger(__name__)


def detect_anomalies(db: Session, expense: Expense, user_id: int) -> List[Anomaly]:
    """
    Detect anomalies for a given expense.
    
    Checks for:
    - Amount-based anomalies (2x category average or overall average)
    - Time-based anomalies (unusual spending hours)
    - Merchant-based anomalies (new merchants not seen in 90 days)
    
    Args:
        db: Database session
        expense: The expense to check for anomalies
        user_id: ID of the user who owns the expense
    
    Returns:
        List of detected Anomaly objects (not yet committed to database)
    """
    anomalies = []
    
    # Skip if expense has no amount
    if not expense.amount:
        return anomalies
    
    # Check amount-based anomalies
    amount_anomaly = _detect_amount_anomaly(db, expense, user_id)
    if amount_anomaly:
        anomalies.append(amount_anomaly)
    
    # Check time-based anomalies
    time_anomaly = _detect_time_anomaly(db, expense, user_id)
    if time_anomaly:
        anomalies.append(time_anomaly)
    
    # Check merchant-based anomalies
    merchant_anomaly = _detect_merchant_anomaly(db, expense, user_id)
    if merchant_anomaly:
        anomalies.append(merchant_anomaly)
    
    # Mark expense as anomalous if any anomalies detected
    if anomalies:
        expense.is_anomalous = True
    
    return anomalies


def _detect_amount_anomaly(db: Session, expense: Expense, user_id: int) -> Optional[Anomaly]:
    """
    Detect amount-based anomalies.
    
    Flags expense if amount exceeds 2x the category average or overall average.
    Requirements: 3.2, 3.3, 3.7
    """
    amount = float(expense.amount)
    category = expense.category
    
    # Calculate category average
    category_avg = None
    if category:
        category_avg_result = db.query(func.avg(Expense.amount)).filter(
            Expense.user_id == user_id,
            Expense.category == category,
            Expense.id != expense.id  # Exclude current expense
        ).scalar()
        
        if category_avg_result:
            category_avg = float(category_avg_result)
    
    # Calculate overall average
    overall_avg_result = db.query(func.avg(Expense.amount)).filter(
        Expense.user_id == user_id,
        Expense.id != expense.id  # Exclude current expense
    ).scalar()
    
    overall_avg = float(overall_avg_result) if overall_avg_result else None
    
    # Check if amount exceeds thresholds
    severity = None
    reason = None
    
    if category_avg and amount > 2 * category_avg:
        # Determine severity based on how much it exceeds
        if amount > 5 * category_avg:
            severity = "high"
        elif amount > 3 * category_avg:
            severity = "medium"
        else:
            severity = "low"
        
        reason = f"Amount ${amount:.2f} exceeds 2x the category '{category}' average of ${category_avg:.2f}"
    
    elif overall_avg and amount > 2 * overall_avg:
        # Check overall average if category check didn't trigger
        if amount > 5 * overall_avg:
            severity = "high"
        elif amount > 3 * overall_avg:
            severity = "medium"
        else:
            severity = "low"
        
        reason = f"Amount ${amount:.2f} exceeds 2x the overall average of ${overall_avg:.2f}"
    
    if severity and reason:
        return Anomaly(
            expense_id=expense.id,
            anomaly_type="amount-based",
            severity=severity,
            reason=reason,
            is_dismissed=False,
            is_acknowledged=False
        )
    
    return None


def _detect_time_anomaly(db: Session, expense: Expense, user_id: int) -> Optional[Anomaly]:
    """
    Detect time-based anomalies.
    
    Flags expense if it occurs outside user's typical spending hours.
    Requirements: 3.4
    """
    # Skip if no time information
    if not expense.time_of_day:
        return None
    
    expense_hour = expense.time_of_day.hour
    
    # Calculate user's typical spending hours
    # Get all expenses with time_of_day for this user
    expenses_with_time = db.query(Expense).filter(
        Expense.user_id == user_id,
        Expense.time_of_day.isnot(None),
        Expense.id != expense.id  # Exclude current expense
    ).all()
    
    if len(expenses_with_time) < 5:
        # Not enough data to determine typical hours
        return None
    
    # Extract hours from all expenses
    hours = [exp.time_of_day.hour for exp in expenses_with_time]
    
    # Calculate typical hours (hours where user has made purchases)
    hour_counts = {}
    for hour in hours:
        hour_counts[hour] = hour_counts.get(hour, 0) + 1
    
    # Consider hours with at least 1 transaction as typical
    typical_hours = set(hour_counts.keys())
    
    # Flag unusual hours (2 AM - 6 AM) if user doesn't typically spend then
    unusual_hours = {2, 3, 4, 5}
    
    if expense_hour in unusual_hours and expense_hour not in typical_hours:
        severity = "medium"
        reason = f"Expense occurred at {expense.time_of_day.strftime('%H:%M')}, which is outside typical spending hours"
        
        return Anomaly(
            expense_id=expense.id,
            anomaly_type="time-based",
            severity=severity,
            reason=reason,
            is_dismissed=False,
            is_acknowledged=False
        )
    
    return None


def _detect_merchant_anomaly(db: Session, expense: Expense, user_id: int) -> Optional[Anomaly]:
    """
    Detect merchant-based anomalies.
    
    Flags expense if merchant hasn't been seen in the last 90 days.
    Requirements: 3.5
    """
    # Skip if no merchant information
    if not expense.merchant:
        return None
    
    # Check if merchant seen in last 90 days
    ninety_days_ago = datetime.now().date() - timedelta(days=90)
    
    previous_merchant_expense = db.query(Expense).filter(
        Expense.user_id == user_id,
        Expense.merchant == expense.merchant,
        Expense.id != expense.id,  # Exclude current expense
        Expense.expense_date >= ninety_days_ago
    ).first()
    
    if not previous_merchant_expense:
        severity = "low"
        reason = f"New merchant '{expense.merchant}' not seen in the last 90 days"
        
        return Anomaly(
            expense_id=expense.id,
            anomaly_type="merchant-based",
            severity=severity,
            reason=reason,
            is_dismissed=False,
            is_acknowledged=False
        )
    
    return None
