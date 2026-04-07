"""
Coach Routes Module

Provides endpoints for AI financial coach features including summary and predictions.
Requirements: 9.1, 9.2, 9.3, 9.4, 9.5, 9.6, 9.7, 6.9, 6.10
"""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from datetime import date, datetime, timedelta
from calendar import monthrange
from sqlalchemy import func
from app.database import get_db
from app.auth import get_current_user
from app.models import User, Expense
from app.services.prediction_service import calculate_predictions
from app.services.analytics_service import get_total_spending, get_category_summary, get_anomaly_count
from app.services.coach_service import generate_insights
from app.services.health_score_service import HealthScoreService
from app.schemas import CoachSummaryResponse, PredictionsResponse, ChatRequest, ChatResponse
from app.middleware.rate_limit import limiter

router = APIRouter(prefix="/coach", tags=["Coach"])


@router.get("/summary", response_model=dict)
@limiter.limit("30/minute")  # Limit coach summary requests
def get_coach_summary(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> dict:
    """
    Get comprehensive coach summary including predictions, insights, and spending trends.
    
    Returns:
        Dictionary containing:
        - monthly_total: Total spending for current month
        - weekly_total: Total spending for last 7 days
        - daily_average: Average daily spending
        - top_categories: Top 3 spending categories
        - budget_status: Budget usage summary
        - anomaly_count: Count of unacknowledged anomalies
        - health_score: Financial health score
        - predictions: Spending predictions
        - recent_insights: Warnings, suggestions, and optimization tips
        - spending_trends: Daily spending for last 30 days
    
    Requirements: 9.1, 9.2, 9.3, 9.4, 9.5, 9.6, 9.7, 6.9, 6.10
    """
    user_id = current_user.id
    today = date.today()
    
    # Calculate monthly total
    current_month = today.month
    current_year = today.year
    first_day_month = date(current_year, current_month, 1)
    
    monthly_expenses = db.query(Expense).filter(
        Expense.user_id == user_id,
        Expense.expense_date >= first_day_month,
        Expense.expense_date <= today
    ).all()
    monthly_total = sum(float(exp.amount or 0) for exp in monthly_expenses)
    
    # Calculate weekly total
    seven_days_ago = today - timedelta(days=7)
    weekly_expenses = db.query(Expense).filter(
        Expense.user_id == user_id,
        Expense.expense_date >= seven_days_ago,
        Expense.expense_date <= today
    ).all()
    weekly_total = sum(float(exp.amount or 0) for exp in weekly_expenses)
    
    # Calculate daily average (for current month)
    days_elapsed = today.day
    daily_average = monthly_total / days_elapsed if days_elapsed > 0 else 0.0
    
    # Get top categories
    category_spending = db.query(
        Expense.category,
        func.sum(Expense.amount).label('total')
    ).filter(
        Expense.user_id == user_id,
        Expense.expense_date >= first_day_month,
        Expense.expense_date <= today,
        Expense.category.isnot(None)
    ).group_by(Expense.category).all()
    
    top_categories = sorted(
        [{"category": cat or "Other", "total": float(total)} for cat, total in category_spending],
        key=lambda x: x["total"],
        reverse=True
    )[:3]
    
    # Get budget status
    from app.services.budget_service import BudgetService
    budget_service = BudgetService(db)
    budgets = budget_service.get_all_budgets_with_metrics(user_id)
    
    budget_status = {
        "total_budgets": len(budgets),
        "budgets_exceeded": sum(1 for b in budgets if b["percentage_used"] > 100),
        "budgets_warning": sum(1 for b in budgets if 80 < b["percentage_used"] <= 100),
        "total_budget_limit": sum(float(b["monthly_limit"]) for b in budgets),
        "total_budget_used": sum(float(b["used_amount"]) for b in budgets)
    }
    
    # Get anomaly count
    anomaly_count = get_anomaly_count(db, user_id)
    
    # Get health score
    health_score_service = HealthScoreService(db)
    health_score_data = health_score_service.calculate_health_score(user_id)
    
    # Get predictions
    predictions = calculate_predictions(user_id, db)
    
    # Get insights
    insights = generate_insights(user_id, db)
    
    # Get spending trends (last 30 days)
    thirty_days_ago = today - timedelta(days=30)
    
    # Create a dictionary for all days in the range
    spending_trends = []
    current_date = thirty_days_ago
    
    while current_date <= today:
        day_expenses = db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.expense_date == current_date
        ).all()
        
        day_total = sum(float(exp.amount or 0) for exp in day_expenses)
        
        spending_trends.append({
            "date": current_date.isoformat(),
            "total": round(day_total, 2)
        })
        
        current_date += timedelta(days=1)
    
    return {
        "monthly_total": round(monthly_total, 2),
        "weekly_total": round(weekly_total, 2),
        "daily_average": round(daily_average, 2),
        "top_categories": top_categories,
        "budget_status": budget_status,
        "anomaly_count": anomaly_count,
        "health_score": {
            "total_score": health_score_data["total_score"],
            "components": {
                "budget_adherence_score": health_score_data["budget_adherence_score"],
                "category_balance_score": health_score_data["category_balance_score"],
                "spending_stability_score": health_score_data["spending_stability_score"],
                "savings_potential_score": health_score_data["savings_potential_score"],
                "anomaly_control_score": health_score_data["anomaly_control_score"]
            }
        },
        "predictions": predictions,
        "recent_insights": insights,
        "spending_trends": spending_trends
    }



@router.get("/predictions", response_model=PredictionsResponse)
@limiter.limit("30/minute")  # Limit prediction requests
def get_predictions(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> PredictionsResponse:
    """
    Get spending predictions for the current user.
    
    Returns:
        Dictionary containing all prediction data
    
    Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.8
    """
    user_id = current_user.id
    predictions = calculate_predictions(user_id, db)
    
    return PredictionsResponse(**predictions)



@router.post("/chat", response_model=ChatResponse)
@limiter.limit("20/minute")  # Limit chat requests to prevent LLM API abuse
def chat_with_coach(
    request: Request,
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> ChatResponse:
    """
    Chat with AI financial coach using natural language.
    
    Args:
        payload: ChatRequest containing:
            - query: Natural language query string
            - conversation_history: Optional list of previous messages
    
    Returns:
        ChatResponse containing:
            - response: Natural language response from coach
    
    Requirements: 15.1, 15.2, 15.3, 15.4, 15.5, 15.6, 15.7, 15.8, 15.9, 7.9, 7.10
    """
    from app.services.chatbot_service import process_query
    
    if not payload.query:
        return ChatResponse(response="Please provide a query.")
    
    # Convert conversation history to dict format
    conversation_history = None
    if payload.conversation_history:
        conversation_history = [
            {"role": msg.role, "content": msg.content}
            for msg in payload.conversation_history
        ]
    
    # Process query with chatbot service
    response = process_query(
        user_id=current_user.id,
        query=payload.query,
        conversation_history=conversation_history,
        db=db
    )
    
    return ChatResponse(response=response)
