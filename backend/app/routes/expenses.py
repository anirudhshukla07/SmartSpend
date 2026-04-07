from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import ExpenseResponse, ExpenseBase
from app.services.expense_service import delete_expense, get_all_expenses, get_expense_by_id, create_expense_from_data
from app.auth import get_current_user
from app.models import User
from app.middleware.rate_limit import limiter

router = APIRouter(prefix="/expenses", tags=["Expenses"])

@router.get("/", response_model=List[ExpenseResponse])
def list_expenses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List all expenses for the authenticated user.
    Requirements: 13.3, 13.4
    """
    expenses = get_all_expenses(db, current_user.id)
    # Add needs_review flag based on confidence_score
    return [ExpenseResponse.from_orm_with_review_flag(exp) for exp in expenses]

@router.get("/{expense_id}", response_model=ExpenseResponse)
def get_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific expense for the authenticated user.
    Requirements: 13.3, 13.4
    """
    expense = get_expense_by_id(db, expense_id, current_user.id)
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    # Add needs_review flag based on confidence_score
    return ExpenseResponse.from_orm_with_review_flag(expense)

@router.post("/", response_model=ExpenseResponse, status_code=201)
@limiter.limit("30/minute")  # Limit manual expense creation
def create_expense_endpoint(
    request: Request,
    expense_data: ExpenseBase,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new expense manually (not from receipt upload).
    Accepts all expense fields including payment_mode, tax_amount, subtotal, items_json.
    Associates expense with authenticated user_id.
    
    Requirements: 1.7, 1.8, 8.1, 8.2, 8.3, 8.4, 8.5
    """
    try:
        expense = create_expense_from_data(
            db=db,
            expense_data=expense_data.model_dump(),
            user_id=current_user.id
        )
        return ExpenseResponse.from_orm_with_review_flag(expense)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create expense: {str(e)}")

@router.delete("/{expense_id}")
def remove_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a specific expense for the authenticated user.
    Requirements: 13.3, 13.4
    """
    expense = delete_expense(db, expense_id, current_user.id)
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    return {"message": "Expense deleted successfully"}
