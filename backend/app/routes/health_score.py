"""
Health Score Routes

Provides endpoints for financial health score calculation and retrieval.
Requirements: 5.8, 5.9, 5.10
"""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import HealthScoreResponse, HealthScoreComponents, HealthScoreTrends
from app.auth import get_current_user
from app.models import User
from app.services.health_score_service import HealthScoreService
from app.middleware.rate_limit import limiter

router = APIRouter(prefix="/health-score", tags=["health-score"])


@router.get("", response_model=HealthScoreResponse)
@limiter.limit("30/minute")  # Limit health score requests
def get_health_score(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get the financial health score for the authenticated user.
    
    Returns:
        - total_score: Overall health score (0-100)
        - components: Breakdown of each component score
        - score_date: Date of the score calculation
        - warning: Warning message if score < 50
        - trends: Score trends over time (weekly, monthly)
    
    Requirements: 5.8, 5.9, 5.10, 13.3, 13.4
    """
    user_id = current_user.id
    service = HealthScoreService(db)
    
    # Calculate and store the health score
    score_data = service.recalculate_daily_score(user_id)
    
    # Get score trends
    trends_data = service.get_score_trends(user_id)
    
    # Build components object
    components = HealthScoreComponents(
        budget_adherence_score=score_data["budget_adherence_score"],
        category_balance_score=score_data["category_balance_score"],
        spending_stability_score=score_data["spending_stability_score"],
        savings_potential_score=score_data["savings_potential_score"],
        anomaly_control_score=score_data["anomaly_control_score"]
    )
    
    # Build trends object
    trends = HealthScoreTrends(
        weekly_trend=trends_data["weekly_trend"],
        monthly_trend=trends_data["monthly_trend"],
        weekly_direction=trends_data["weekly_direction"],
        monthly_direction=trends_data["monthly_direction"]
    )
    
    # Generate warning if score is low
    warning = None
    if service.should_generate_warning(score_data["total_score"]):
        warning = f"Your financial health score is {score_data['total_score']:.1f}/100. Consider reviewing your spending habits and budget adherence."
    
    return HealthScoreResponse(
        total_score=score_data["total_score"],
        components=components,
        score_date=str(score_data["score_date"]),
        warning=warning,
        trends=trends
    )
