"""
Category Intelligence Routes Module

Provides endpoints for category-based spending analysis and insights.
Requirements: 18.1, 18.2, 18.3, 18.4, 18.5, 18.6
"""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import get_current_user
from app.models import User
from app.services.category_service import CategoryService
from app.middleware.rate_limit import limiter

router = APIRouter(prefix="/category", tags=["Category Intelligence"])


@router.get("/averages")
def get_category_averages(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get average spending per category over 30, 60, and 90 day periods.
    
    Returns:
        Dictionary mapping categories to their spending averages
    
    Requirements: 18.1
    """
    service = CategoryService(db)
    return service.get_all_category_averages(current_user.id)


@router.get("/ranges")
def get_spending_ranges(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get typical spending ranges for each category.
    
    Returns:
        Dictionary mapping categories to their spending ranges
    
    Requirements: 18.2
    """
    service = CategoryService(db)
    return service.get_all_spending_ranges(current_user.id)


@router.get("/trends")
def get_spending_trends(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get spending trends (upward/downward) for each category.
    
    Returns:
        Dictionary mapping categories to their trends
    
    Requirements: 18.3
    """
    service = CategoryService(db)
    return service.get_all_category_trends(current_user.id)


@router.get("/merchants")
def get_frequent_merchants(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get most frequent merchants per category.
    
    Returns:
        Dictionary mapping categories to their frequent merchants
    
    Requirements: 18.4
    """
    service = CategoryService(db)
    return service.get_all_frequent_merchants(current_user.id)


@router.get("/budget-suggestions")
def get_budget_suggestions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get budget suggestions for categories without budgets.
    
    Returns:
        List of budget suggestions
    
    Requirements: 18.5, 18.6
    """
    service = CategoryService(db)
    return {"suggestions": service.suggest_missing_budgets(current_user.id)}


@router.get("/intelligence")
def get_category_intelligence(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get comprehensive category intelligence summary.
    
    Returns:
        Dictionary with all category intelligence data
    
    Requirements: 18.1, 18.2, 18.3, 18.4, 18.5, 18.6
    """
    service = CategoryService(db)
    return service.get_category_intelligence_summary(current_user.id)
