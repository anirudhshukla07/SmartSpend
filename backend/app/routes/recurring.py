"""
Recurring Expense Routes Module

Provides endpoints for recurring expense detection and analysis.
Requirements: 19.1, 19.2, 19.3, 19.4, 19.5, 19.6, 19.7
"""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import get_current_user
from app.models import User
from app.services.recurring_service import RecurringService
from app.agents.insight_agent import generate_recurring_expense_suggestions
from app.middleware.rate_limit import limiter

router = APIRouter(prefix="/recurring", tags=["Recurring Expenses"])


@router.get("/detect")
def detect_recurring_expenses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Detect recurring expenses for the current user.
    
    Returns:
        List of detected recurring expense patterns
    
    Requirements: 19.1, 19.2, 19.3
    """
    service = RecurringService(db)
    return {"recurring_expenses": service.detect_recurring_expenses(current_user.id)}


@router.get("/analysis")
def get_recurring_analysis(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get analysis of recurring expenses including averages and frequency.
    
    Returns:
        Dictionary with recurring expense analysis
    
    Requirements: 19.4
    """
    service = RecurringService(db)
    return service.calculate_recurring_analysis(current_user.id)


@router.get("/annual-cost")
def get_annual_cost_estimate(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get estimated annual cost of recurring expenses.
    
    Returns:
        Dictionary with annual cost estimates
    
    Requirements: 19.5
    """
    service = RecurringService(db)
    return service.estimate_annual_cost(current_user.id)


@router.get("/list")
def list_recurring_expenses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get list of all detected recurring expenses.
    
    Returns:
        List of recurring expense patterns
    
    Requirements: 19.6
    """
    service = RecurringService(db)
    return {"recurring_expenses": service.get_all_recurring_expenses(current_user.id)}


@router.get("/summary")
def get_recurring_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get comprehensive recurring expense summary.
    
    Returns:
        Dictionary with all recurring expense data
    
    Requirements: 19.4, 19.5, 19.6
    """
    service = RecurringService(db)
    return service.get_recurring_summary(current_user.id)


@router.get("/suggestions")
def get_recurring_suggestions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get suggestions for reviewing recurring expenses.
    
    Returns:
        List of suggestions for potential savings
    
    Requirements: 19.7
    """
    suggestions = generate_recurring_expense_suggestions(db, current_user.id)
    return {"suggestions": suggestions}
