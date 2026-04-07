"""
Expense Service Module

Handles expense CRUD operations and stores enhanced receipt data.
Requirements: 1.7, 1.8, 8.1, 8.2, 8.3, 8.4, 8.5
"""

import json
import logging
from datetime import datetime
from sqlalchemy.orm import Session
from app.models import Expense
from app.services.anomaly_service import detect_anomalies

logger = logging.getLogger(__name__)


def create_expense(db: Session, expense_data: dict, raw_text: str, file_path: str, user_id: int = None) -> Expense:
    """
    Create a new expense from receipt data.
    
    Args:
        db: Database session
        expense_data: Parsed expense data from receipt_service
        raw_text: Original OCR text
        file_path: Path to uploaded receipt image
        user_id: ID of authenticated user (optional for now, required later)
    
    Returns:
        Created Expense object
    """
    
    # Convert line_items to JSON string if present
    items_json = None
    if expense_data.get("line_items"):
        try:
            items_json = json.dumps(expense_data["line_items"])
        except Exception as e:
            logger.error(f"Failed to serialize line_items: {e}")
    
    # Parse time_of_day if present
    time_of_day = None
    if expense_data.get("time_of_day"):
        try:
            time_of_day = datetime.strptime(expense_data["time_of_day"], "%H:%M:%S").time()
        except Exception as e:
            logger.warning(f"Failed to parse time_of_day: {e}")
    
    # Parse expense_date if present
    expense_date = None
    if expense_data.get("expense_date"):
        try:
            if isinstance(expense_data["expense_date"], str):
                expense_date = datetime.strptime(expense_data["expense_date"], "%Y-%m-%d").date()
            else:
                expense_date = expense_data["expense_date"]
        except Exception as e:
            logger.warning(f"Failed to parse expense_date: {e}")
    
    # Create expense object
    expense = Expense(
        user_id=user_id,
        merchant=expense_data.get("merchant"),
        amount=expense_data.get("amount"),
        expense_date=expense_date,
        category=expense_data.get("category"),
        payment_mode=expense_data.get("payment_mode"),
        tax_amount=expense_data.get("tax_amount"),
        subtotal=expense_data.get("subtotal"),
        items_json=items_json,
        time_of_day=time_of_day,
        raw_text=raw_text,
        file_path=file_path,
        confidence_score=expense_data.get("confidence_score", 0.0),
        is_anomalous=False  # Will be set by anomaly detection service later
    )
    
    db.add(expense)
    db.commit()
    db.refresh(expense)
    
    # Detect and store anomalies
    if user_id:
        anomalies = detect_anomalies(db, expense, user_id)
        for anomaly in anomalies:
            db.add(anomaly)
        if anomalies:
            db.commit()
            logger.info(f"Detected {len(anomalies)} anomalies for expense {expense.id}")
    
    logger.info(f"Created expense {expense.id} with confidence {expense.confidence_score}")
    return expense


def create_expense_from_data(db: Session, expense_data: dict, user_id: int) -> Expense:
    """
    Create a new expense from manual entry (not from receipt upload).
    
    Args:
        db: Database session
        expense_data: Expense data dictionary
        user_id: ID of authenticated user
    
    Returns:
        Created Expense object
    """
    
    # Convert line_items to JSON string if present and not already a string
    items_json = expense_data.get("items_json")
    if items_json and not isinstance(items_json, str):
        try:
            items_json = json.dumps(items_json)
        except Exception as e:
            logger.error(f"Failed to serialize items_json: {e}")
            items_json = None
    
    # Create expense object
    expense = Expense(
        user_id=user_id,
        merchant=expense_data.get("merchant"),
        amount=expense_data.get("amount"),
        expense_date=expense_data.get("expense_date"),
        category=expense_data.get("category"),
        payment_mode=expense_data.get("payment_mode"),
        tax_amount=expense_data.get("tax_amount"),
        subtotal=expense_data.get("subtotal"),
        items_json=items_json,
        time_of_day=expense_data.get("time_of_day"),
        raw_text=expense_data.get("raw_text"),
        file_path=expense_data.get("file_path"),
        confidence_score=expense_data.get("confidence_score", 1.0),  # Default to 1.0 for manual entry
        is_anomalous=expense_data.get("is_anomalous", False)
    )
    
    db.add(expense)
    db.commit()
    db.refresh(expense)
    
    # Detect and store anomalies
    anomalies = detect_anomalies(db, expense, user_id)
    for anomaly in anomalies:
        db.add(anomaly)
    if anomalies:
        db.commit()
        logger.info(f"Detected {len(anomalies)} anomalies for expense {expense.id}")
    
    logger.info(f"Created manual expense {expense.id} for user {user_id}")
    return expense


def get_all_expenses(db: Session, user_id: int):
    """
    Get all expenses for a specific user.
    Requirements: 13.3, 13.4
    """
    return db.query(Expense).filter(Expense.user_id == user_id).order_by(Expense.created_at.desc()).all()


def get_expense_by_id(db: Session, expense_id: int, user_id: int):
    """
    Get a specific expense by ID for a specific user.
    Requirements: 13.3, 13.4
    """
    return db.query(Expense).filter(
        Expense.id == expense_id,
        Expense.user_id == user_id
    ).first()


def delete_expense(db: Session, expense_id: int, user_id: int):
    """
    Delete a specific expense for a specific user.
    Requirements: 13.3, 13.4
    """
    expense = db.query(Expense).filter(
        Expense.id == expense_id,
        Expense.user_id == user_id
    ).first()
    if not expense:
        return None
    db.delete(expense)
    db.commit()
    return expense
