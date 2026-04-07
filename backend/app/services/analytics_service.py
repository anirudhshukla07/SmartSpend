from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models import Expense, Anomaly

def get_total_spending(db: Session, user_id: int):
    """
    Get total spending for a specific user.
    
    Requirements: 13.3, 13.4
    """
    return float(db.query(func.coalesce(func.sum(Expense.amount), 0)).filter(
        Expense.user_id == user_id
    ).scalar())

def get_category_summary(db: Session, user_id: int):
    """
    Get category summary for a specific user.
    
    Requirements: 13.3, 13.4
    """
    rows = db.query(
        Expense.category,
        func.coalesce(func.sum(Expense.amount), 0).label("total")
    ).filter(
        Expense.user_id == user_id
    ).group_by(Expense.category).all()
    return [{"category": row.category or "Others", "total": float(row.total)} for row in rows]

def get_monthly_summary(db: Session, user_id: int):
    """
    Get monthly summary for a specific user.
    
    Requirements: 13.3, 13.4
    """
    rows = db.query(
        func.to_char(Expense.expense_date, 'YYYY-MM').label("month"),
        func.coalesce(func.sum(Expense.amount), 0).label("total")
    ).filter(
        Expense.user_id == user_id,
        Expense.expense_date.isnot(None)
    ).group_by(
        func.to_char(Expense.expense_date, 'YYYY-MM')
    ).order_by(
        func.to_char(Expense.expense_date, 'YYYY-MM')
    ).all()
    return [{"month": row.month, "total": float(row.total)} for row in rows]

def get_anomaly_count(db: Session, user_id: int) -> int:
    """
    Get count of unacknowledged, non-dismissed anomalies for a user.
    
    Requirements: 3.8, 11.6
    """
    count = db.query(Anomaly).join(Expense).filter(
        Expense.user_id == user_id,
        Anomaly.is_dismissed == False,
        Anomaly.is_acknowledged == False
    ).count()
    return count

def get_spending_trends(db: Session, user_id: int, start_date=None, end_date=None):
    """
    Get daily spending data for the last 30 days (or custom date range).

    Requirements: 12.1, 12.6

    Args:
        db: Database session
        user_id: User ID
        start_date: Optional start date for filtering
        end_date: Optional end date for filtering

    Returns:
        List of daily spending data with date and total
    """
    from datetime import datetime, timedelta

    # Default to last 30 days if no date range provided
    if not end_date:
        end_date = datetime.now().date()
    if not start_date:
        start_date = end_date - timedelta(days=30)

    query = db.query(
        Expense.expense_date,
        func.coalesce(func.sum(Expense.amount), 0).label("total")
    ).filter(
        Expense.user_id == user_id,
        Expense.expense_date.isnot(None),
        Expense.expense_date >= start_date,
        Expense.expense_date <= end_date
    ).group_by(Expense.expense_date).order_by(Expense.expense_date)

    rows = query.all()
    return [{"date": row.expense_date.isoformat(), "total": float(row.total)} for row in rows]


def get_category_breakdown(db: Session, user_id: int, start_date=None, end_date=None):
    """
    Get category spending breakdown as percentages.

    Requirements: 12.2, 12.6

    Args:
        db: Database session
        user_id: User ID
        start_date: Optional start date for filtering
        end_date: Optional end date for filtering

    Returns:
        List of categories with total spending and percentage
    """
    from datetime import datetime

    # Build query with optional date filtering
    query = db.query(
        Expense.category,
        func.coalesce(func.sum(Expense.amount), 0).label("total")
    ).filter(Expense.user_id == user_id)

    if start_date:
        query = query.filter(Expense.expense_date >= start_date)
    if end_date:
        query = query.filter(Expense.expense_date <= end_date)

    rows = query.group_by(Expense.category).all()

    # Calculate total spending across all categories
    total_spending = sum(float(row.total) for row in rows)

    # Calculate percentages
    result = []
    for row in rows:
        category_total = float(row.total)
        percentage = (category_total / total_spending * 100) if total_spending > 0 else 0
        result.append({
            "category": row.category or "Others",
            "total": category_total,
            "percentage": round(percentage, 2)
        })

    return result


def get_weekday_weekend_comparison(db: Session, user_id: int):
    """
    Get spending comparison between weekdays and weekends.

    Requirements: 12.3

    Args:
        db: Database session
        user_id: User ID

    Returns:
        Dictionary with weekday and weekend spending totals and averages
    """
    from sqlalchemy import extract, case

    # Query expenses with day of week calculation
    # PostgreSQL: extract(dow from date) returns 0=Sunday, 6=Saturday
    # SQLite: strftime('%w', date) returns 0=Sunday, 6=Saturday
    expenses = db.query(Expense).filter(
        Expense.user_id == user_id,
        Expense.expense_date.isnot(None)
    ).all()

    weekday_total = 0.0
    weekend_total = 0.0
    weekday_count = 0
    weekend_count = 0

    for expense in expenses:
        # Get day of week (0=Monday, 6=Sunday in Python)
        day_of_week = expense.expense_date.weekday()
        amount = float(expense.amount or 0)

        # Saturday=5, Sunday=6 are weekends
        if day_of_week >= 5:
            weekend_total += amount
            weekend_count += 1
        else:
            weekday_total += amount
            weekday_count += 1

    weekday_average = weekday_total / weekday_count if weekday_count > 0 else 0
    weekend_average = weekend_total / weekend_count if weekend_count > 0 else 0

    return {
        "weekday_total": round(weekday_total, 2),
        "weekend_total": round(weekend_total, 2),
        "weekday_average": round(weekday_average, 2),
        "weekend_average": round(weekend_average, 2),
        "weekday_count": weekday_count,
        "weekend_count": weekend_count
    }


def get_month_comparison(db: Session, user_id: int):
    """
    Get spending comparison for current vs previous month.

    Requirements: 12.4

    Args:
        db: Database session
        user_id: User ID

    Returns:
        Dictionary with current and previous month spending and comparison
    """
    from datetime import datetime, timedelta
    from dateutil.relativedelta import relativedelta

    # Get current month start and end
    now = datetime.now()
    current_month_start = now.replace(day=1).date()

    # Get next month start (which is current month end + 1 day)
    if now.month == 12:
        next_month_start = now.replace(year=now.year + 1, month=1, day=1).date()
    else:
        next_month_start = now.replace(month=now.month + 1, day=1).date()

    # Get previous month start and end
    if now.month == 1:
        previous_month_start = now.replace(year=now.year - 1, month=12, day=1).date()
    else:
        previous_month_start = now.replace(month=now.month - 1, day=1).date()
    previous_month_end = current_month_start - timedelta(days=1)

    # Query current month spending
    current_month_total = float(db.query(
        func.coalesce(func.sum(Expense.amount), 0)
    ).filter(
        Expense.user_id == user_id,
        Expense.expense_date >= current_month_start,
        Expense.expense_date < next_month_start
    ).scalar() or 0)

    # Query previous month spending
    previous_month_total = float(db.query(
        func.coalesce(func.sum(Expense.amount), 0)
    ).filter(
        Expense.user_id == user_id,
        Expense.expense_date >= previous_month_start,
        Expense.expense_date <= previous_month_end
    ).scalar() or 0)

    # Calculate difference and percentage change
    difference = current_month_total - previous_month_total
    percentage_change = (difference / previous_month_total * 100) if previous_month_total > 0 else 0

    return {
        "current_month": current_month_start.strftime("%Y-%m"),
        "current_month_total": round(current_month_total, 2),
        "previous_month": previous_month_start.strftime("%Y-%m"),
        "previous_month_total": round(previous_month_total, 2),
        "difference": round(difference, 2),
        "percentage_change": round(percentage_change, 2)
    }


def get_time_distribution(db: Session, user_id: int):
    """
    Get spending distribution by hour of day.

    Requirements: 12.5

    Args:
        db: Database session
        user_id: User ID

    Returns:
        List of hourly spending data with hour and total
    """
    # Query expenses with time_of_day
    expenses = db.query(Expense).filter(
        Expense.user_id == user_id,
        Expense.time_of_day.isnot(None)
    ).all()

    # Initialize hourly buckets (0-23)
    hourly_spending = {hour: 0.0 for hour in range(24)}

    # Aggregate spending by hour
    for expense in expenses:
        if expense.time_of_day:
            hour = expense.time_of_day.hour
            amount = float(expense.amount or 0)
            hourly_spending[hour] += amount

    # Convert to list format
    result = []
    for hour in range(24):
        result.append({
            "hour": hour,
            "total": round(hourly_spending[hour], 2)
        })

    return result

