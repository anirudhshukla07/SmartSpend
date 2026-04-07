from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models import Expense

def handle_query(db: Session, user_query: str, user_id: int) -> str:
    """
    Handle user query for a specific user.
    
    Args:
        db: Database session
        user_query: User's natural language query
        user_id: ID of authenticated user
    
    Returns:
        Response string
    
    Requirements: 13.3, 13.4
    """
    q = user_query.lower()

    if "total" in q or "how much" in q:
        total = db.query(func.coalesce(func.sum(Expense.amount), 0)).filter(
            Expense.user_id == user_id
        ).scalar()
        return f"Your total spending is ₹{float(total):.2f}."

    if "food" in q or "dining" in q or "groceries" in q:
        total = db.query(func.coalesce(func.sum(Expense.amount), 0)).filter(
            Expense.user_id == user_id,
            Expense.category.in_(["Food", "Groceries"])
        ).scalar()
        return f"You spent ₹{float(total):.2f} on food and groceries."

    if "travel" in q or "transport" in q:
        total = db.query(func.coalesce(func.sum(Expense.amount), 0)).filter(
            Expense.user_id == user_id,
            Expense.category == "Travel"
        ).scalar()
        return f"You spent ₹{float(total):.2f} on travel."

    if "shopping" in q:
        total = db.query(func.coalesce(func.sum(Expense.amount), 0)).filter(
            Expense.user_id == user_id,
            Expense.category == "Shopping"
        ).scalar()
        return f"You spent ₹{float(total):.2f} on shopping."

    return "I can answer questions about total spending, food, groceries, travel, and shopping."
