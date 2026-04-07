"""
Anomaly Management Routes

Provides endpoints for listing, acknowledging, and dismissing anomalies.
Requirements: 11.1-11.7
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import AnomalyResponse, AnomalyActionResponse, ExpenseResponse
from app.models import Anomaly, Expense, User
from app.auth import get_current_user
from app.middleware.rate_limit import limiter

router = APIRouter(prefix="/anomalies", tags=["Anomalies"])


@router.get("/", response_model=List[AnomalyResponse])
def list_anomalies(
    include_dismissed: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List all anomalies for the authenticated user.
    
    By default, filters out dismissed anomalies.
    Set include_dismissed=true to see all anomalies.
    
    Requirements: 11.1, 11.2, 11.5
    """
    # Query anomalies with their associated expenses
    query = db.query(Anomaly).join(Expense).filter(
        Expense.user_id == current_user.id
    )
    
    # Filter out dismissed anomalies by default
    if not include_dismissed:
        query = query.filter(Anomaly.is_dismissed == False)
    
    # Order by creation date (newest first)
    anomalies = query.order_by(Anomaly.created_at.desc()).all()
    
    # Build response with expense details
    response = []
    for anomaly in anomalies:
        expense = db.query(Expense).filter(Expense.id == anomaly.expense_id).first()
        anomaly_dict = {
            "id": anomaly.id,
            "expense_id": anomaly.expense_id,
            "anomaly_type": anomaly.anomaly_type,
            "severity": anomaly.severity,
            "reason": anomaly.reason,
            "is_dismissed": anomaly.is_dismissed,
            "is_acknowledged": anomaly.is_acknowledged,
            "created_at": anomaly.created_at,
            "expense": ExpenseResponse.from_orm_with_review_flag(expense) if expense else None
        }
        response.append(AnomalyResponse(**anomaly_dict))
    
    return response


@router.post("/{anomaly_id}/acknowledge", response_model=AnomalyActionResponse)
@limiter.limit("30/minute")  # Limit anomaly actions
def acknowledge_anomaly(
    request: Request,
    anomaly_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Acknowledge an anomaly.
    
    Marks the anomaly as acknowledged by the user.
    Requirements: 11.3
    """
    # Get anomaly and verify ownership
    anomaly = db.query(Anomaly).join(Expense).filter(
        Anomaly.id == anomaly_id,
        Expense.user_id == current_user.id
    ).first()
    
    if not anomaly:
        raise HTTPException(status_code=404, detail="Anomaly not found")
    
    # Mark as acknowledged
    anomaly.is_acknowledged = True
    db.commit()
    db.refresh(anomaly)
    
    # Get expense details
    expense = db.query(Expense).filter(Expense.id == anomaly.expense_id).first()
    
    anomaly_dict = {
        "id": anomaly.id,
        "expense_id": anomaly.expense_id,
        "anomaly_type": anomaly.anomaly_type,
        "severity": anomaly.severity,
        "reason": anomaly.reason,
        "is_dismissed": anomaly.is_dismissed,
        "is_acknowledged": anomaly.is_acknowledged,
        "created_at": anomaly.created_at,
        "expense": ExpenseResponse.from_orm_with_review_flag(expense) if expense else None
    }
    
    return AnomalyActionResponse(
        message="Anomaly acknowledged successfully",
        anomaly=AnomalyResponse(**anomaly_dict)
    )


@router.post("/{anomaly_id}/dismiss", response_model=AnomalyActionResponse)
@limiter.limit("30/minute")  # Limit anomaly actions
def dismiss_anomaly(
    request: Request,
    anomaly_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Dismiss an anomaly as a false positive.
    
    Marks the anomaly as dismissed so it won't appear in default views.
    Requirements: 11.4, 11.5
    """
    # Get anomaly and verify ownership
    anomaly = db.query(Anomaly).join(Expense).filter(
        Anomaly.id == anomaly_id,
        Expense.user_id == current_user.id
    ).first()
    
    if not anomaly:
        raise HTTPException(status_code=404, detail="Anomaly not found")
    
    # Mark as dismissed
    anomaly.is_dismissed = True
    db.commit()
    db.refresh(anomaly)
    
    # Get expense details
    expense = db.query(Expense).filter(Expense.id == anomaly.expense_id).first()
    
    anomaly_dict = {
        "id": anomaly.id,
        "expense_id": anomaly.expense_id,
        "anomaly_type": anomaly.anomaly_type,
        "severity": anomaly.severity,
        "reason": anomaly.reason,
        "is_dismissed": anomaly.is_dismissed,
        "is_acknowledged": anomaly.is_acknowledged,
        "created_at": anomaly.created_at,
        "expense": ExpenseResponse.from_orm_with_review_flag(expense) if expense else None
    }
    
    return AnomalyActionResponse(
        message="Anomaly dismissed successfully",
        anomaly=AnomalyResponse(**anomaly_dict)
    )
