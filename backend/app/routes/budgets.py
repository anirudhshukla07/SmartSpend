from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models import Budget, User
from app.schemas import BudgetCreate, BudgetUpdate, BudgetResponse, BudgetProgressResponse
from app.auth import get_current_user
from app.services.budget_service import BudgetService
from app.middleware.rate_limit import limiter
from datetime import date
from calendar import monthrange

router = APIRouter(prefix="/budgets", tags=["budgets"])

@router.post("", response_model=BudgetResponse, status_code=201)
@limiter.limit("20/minute")  # Limit budget creation
def create_budget(
    request: Request,
    budget_data: BudgetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new budget for the authenticated user.
    Requirements: 2.1, 2.2, 2.10
    """
    user_id = current_user.id
    
    # Check if budget already exists for this category
    existing_budget = db.query(Budget).filter(
        Budget.user_id == user_id,
        Budget.category == budget_data.category
    ).first()
    
    if existing_budget:
        raise HTTPException(
            status_code=400,
            detail=f"Budget for category '{budget_data.category}' already exists"
        )
    
    # Create new budget
    new_budget = Budget(
        user_id=user_id,
        category=budget_data.category,
        monthly_limit=budget_data.monthly_limit,
        start_date=budget_data.start_date,
        used_amount=0.0
    )
    
    db.add(new_budget)
    db.commit()
    db.refresh(new_budget)
    
    return new_budget

@router.get("", response_model=List[BudgetResponse])
def list_budgets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List all budgets for the authenticated user.
    Requirements: 2.1, 2.2, 2.10
    """
    user_id = current_user.id
    
    budgets = db.query(Budget).filter(Budget.user_id == user_id).all()
    
    return budgets

@router.put("/{budget_id}", response_model=BudgetResponse)
@limiter.limit("20/minute")  # Limit budget updates
def update_budget(
    request: Request,
    budget_id: int,
    budget_data: BudgetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update an existing budget.
    Requirements: 2.1, 2.2, 2.10
    """
    user_id = current_user.id
    
    # Find the budget
    budget = db.query(Budget).filter(
        Budget.id == budget_id,
        Budget.user_id == user_id
    ).first()
    
    if not budget:
        raise HTTPException(status_code=404, detail="Budget not found")
    
    # Update fields if provided
    if budget_data.category is not None:
        budget.category = budget_data.category
    if budget_data.monthly_limit is not None:
        budget.monthly_limit = budget_data.monthly_limit
    if budget_data.start_date is not None:
        budget.start_date = budget_data.start_date
    
    db.commit()
    db.refresh(budget)
    
    return budget

@router.delete("/{budget_id}", status_code=204)
def delete_budget(
    budget_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a budget.
    Requirements: 2.1, 2.2, 2.10
    """
    user_id = current_user.id
    
    # Find the budget
    budget = db.query(Budget).filter(
        Budget.id == budget_id,
        Budget.user_id == user_id
    ).first()
    
    if not budget:
        raise HTTPException(status_code=404, detail="Budget not found")
    
    db.delete(budget)
    db.commit()
    
    return None


@router.get("/progress", response_model=List[BudgetProgressResponse])
def get_budget_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get budget progress for all user budgets with metrics.
    Returns budgets sorted by percentage_used descending.
    Requirements: 10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 10.7
    """
    user_id = current_user.id
    budget_service = BudgetService(db)
    
    # Get all budgets for user
    budgets = db.query(Budget).filter(Budget.user_id == user_id).all()
    
    # Calculate days remaining in current month
    today = date.today()
    last_day_num = monthrange(today.year, today.month)[1]
    days_remaining = last_day_num - today.day
    
    progress_list = []
    
    for budget in budgets:
        # Get metrics
        metrics = budget_service.get_budget_metrics(budget)
        
        # Get projection
        projection = budget_service.calculate_budget_projection(budget, user_id)
        
        # Determine color status based on percentage_used
        percentage_used = metrics["percentage_used"]
        if percentage_used > 100:
            color_status = "red"
        elif percentage_used > 90:
            color_status = "orange"
        elif percentage_used > 70:
            color_status = "yellow"
        else:
            color_status = "green"
        
        progress_data = BudgetProgressResponse(
            id=budget.id,
            user_id=budget.user_id,
            category=budget.category,
            monthly_limit=budget.monthly_limit,
            start_date=budget.start_date,
            used_amount=budget.used_amount,
            remaining_amount=metrics["remaining_amount"],
            percentage_used=metrics["percentage_used"],
            projected_month_end_usage=projection["projected_month_end_usage"],
            color_status=color_status,
            days_remaining=days_remaining,
            created_at=budget.created_at,
            updated_at=budget.updated_at
        )
        
        progress_list.append(progress_data)
    
    # Sort by percentage_used descending
    progress_list.sort(key=lambda x: x.percentage_used, reverse=True)
    
    return progress_list
