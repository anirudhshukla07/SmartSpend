from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from typing import Optional
from app.agents.insight_agent import generate_insights
from app.database import get_db
from app.schemas import (
    CategorySummaryItem,
    CategorySummaryResponse,
    DashboardSummaryResponse,
    MonthlySummaryItem,
    MonthlySummaryResponse,
    TotalSpendingResponse,
)
from app.services.analytics_service import (
    get_anomaly_count,
    get_category_summary,
    get_monthly_summary,
    get_total_spending
)
from app.auth import get_current_user
from app.models import User
from app.middleware.rate_limit import limiter

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/total-spending", response_model=TotalSpendingResponse)
def total_spending(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get total spending for authenticated user.
    
    Requirements: 13.3, 13.4
    """
    return TotalSpendingResponse(total_spending=get_total_spending(db, current_user.id))

@router.get("/category-summary", response_model=CategorySummaryResponse)
def category_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get category summary for authenticated user.
    
    Requirements: 13.3, 13.4
    """
    data = get_category_summary(db, current_user.id)
    return CategorySummaryResponse(categories=[CategorySummaryItem(**item) for item in data])

@router.get("/monthly-summary", response_model=MonthlySummaryResponse)
def monthly_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get monthly summary for authenticated user.
    
    Requirements: 13.3, 13.4
    """
    data = get_monthly_summary(db, current_user.id)
    return MonthlySummaryResponse(months=[MonthlySummaryItem(**item) for item in data])

@router.get("/insights")
def insights(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get financial insights including recurring expense suggestions.
    
    Requirements: 6.1, 6.2, 6.5, 19.7
    """
    from app.services.recurring_service import RecurringService
    
    total = get_total_spending(db)
    categories = get_category_summary(db)
    
    # Get recurring expense summary
    recurring_service = RecurringService(db)
    recurring_summary = recurring_service.get_recurring_summary(current_user.id)
    
    # Generate insights with recurring data
    insight_list = generate_insights(total, categories, recurring_summary)
    
    return {"insights": insight_list}

@router.get("/dashboard-summary", response_model=DashboardSummaryResponse)
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get dashboard summary including total spending, anomaly count, and top categories.
    
    Requirements: 3.8, 3.9, 11.6, 11.7
    """
    total = get_total_spending(db)
    anomaly_count = get_anomaly_count(db, current_user.id)
    categories = get_category_summary(db)
    
    # Get top 3 categories by spending
    top_categories = sorted(categories, key=lambda x: x["total"], reverse=True)[:3]
    
    return DashboardSummaryResponse(
        total_spending=total,
        anomaly_count=anomaly_count,
        top_categories=[CategorySummaryItem(**cat) for cat in top_categories]
    )

@router.get("/trends")
@limiter.limit("50/minute")  # Limit analytics requests
def spending_trends(
    request: Request,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get daily spending trends for the last 30 days (or custom date range).

    Requirements: 12.1, 12.6

    Args:
        start_date: Optional start date (YYYY-MM-DD format)
        end_date: Optional end date (YYYY-MM-DD format)

    Returns:
        Daily spending data with date and total
    """
    from datetime import datetime
    from app.services.analytics_service import get_spending_trends
    from app.schemas import SpendingTrendsResponse, SpendingTrendItem

    # Parse dates if provided
    parsed_start = datetime.fromisoformat(start_date).date() if start_date else None
    parsed_end = datetime.fromisoformat(end_date).date() if end_date else None

    trends = get_spending_trends(db, current_user.id, parsed_start, parsed_end)
    return SpendingTrendsResponse(trends=[SpendingTrendItem(**item) for item in trends])


@router.get("/categories")
@limiter.limit("50/minute")  # Limit analytics requests
def category_breakdown(
    request: Request,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get category spending breakdown as percentages.

    Requirements: 12.2, 12.6

    Args:
        start_date: Optional start date (YYYY-MM-DD format)
        end_date: Optional end date (YYYY-MM-DD format)

    Returns:
        Category spending data with totals and percentages
    """
    from datetime import datetime
    from app.services.analytics_service import get_category_breakdown
    from app.schemas import CategoryBreakdownResponse, CategoryBreakdownItem

    # Parse dates if provided
    parsed_start = datetime.fromisoformat(start_date).date() if start_date else None
    parsed_end = datetime.fromisoformat(end_date).date() if end_date else None

    categories = get_category_breakdown(db, current_user.id, parsed_start, parsed_end)
    return CategoryBreakdownResponse(categories=[CategoryBreakdownItem(**item) for item in categories])


@router.get("/weekday-weekend")
def weekday_weekend_comparison(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get spending comparison between weekdays and weekends.

    Requirements: 12.3

    Returns:
        Weekday vs weekend spending totals and averages
    """
    from app.services.analytics_service import get_weekday_weekend_comparison
    from app.schemas import WeekdayWeekendResponse

    comparison = get_weekday_weekend_comparison(db, current_user.id)
    return WeekdayWeekendResponse(**comparison)


@router.get("/month-comparison")
def month_comparison(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get spending comparison for current vs previous month.

    Requirements: 12.4

    Returns:
        Current and previous month spending with difference and percentage change
    """
    from app.services.analytics_service import get_month_comparison
    from app.schemas import MonthComparisonResponse

    comparison = get_month_comparison(db, current_user.id)
    return MonthComparisonResponse(**comparison)


@router.get("/time-distribution")
def time_distribution(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get spending distribution by hour of day.

    Requirements: 12.5

    Returns:
        Hourly spending distribution (0-23 hours)
    """
    from app.services.analytics_service import get_time_distribution
    from app.schemas import TimeDistributionResponse, TimeDistributionItem

    distribution = get_time_distribution(db, current_user.id)
    return TimeDistributionResponse(distribution=[TimeDistributionItem(**item) for item in distribution])

