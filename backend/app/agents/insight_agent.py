"""
Insight Agent Module

Generates financial insights and suggestions for users.
Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 19.7
"""

from typing import List, Dict, Optional
from sqlalchemy.orm import Session


def generate_insights(
    total_spending: float, 
    category_summary: list, 
    recurring_summary: Optional[Dict] = None
) -> list:
    """
    Generate financial insights based on spending data.
    
    Args:
        total_spending: Total spending amount
        category_summary: List of category spending summaries
        recurring_summary: Optional recurring expense summary
    
    Returns:
        List of insight strings
    
    Requirements: 6.1, 6.2, 6.5, 19.7
    """
    insights = [f"Your total recorded spending is ₹{total_spending:.2f}."]
    
    if category_summary:
        top_category = max(category_summary, key=lambda x: x["total"])
        insights.append(f"Your highest spending category is {top_category['category']} at ₹{top_category['total']:.2f}.")
    
    if total_spending > 5000:
        insights.append("Your spending is relatively high. You may want to review recent expenses.")
    
    # Add recurring expense insights
    if recurring_summary:
        analysis = recurring_summary.get("analysis", {})
        annual_cost = recurring_summary.get("annual_cost_estimate", {})
        
        recurring_count = analysis.get("total_recurring_expenses", 0)
        monthly_cost = analysis.get("total_monthly_cost", 0.0)
        annual_total = annual_cost.get("total_annual_cost", 0.0)
        
        if recurring_count > 0:
            insights.append(
                f"You have {recurring_count} recurring expenses costing approximately "
                f"₹{monthly_cost:.2f}/month (₹{annual_total:.2f}/year)."
            )
            
            # Suggest reviewing recurring expenses if they're significant
            if monthly_cost > total_spending * 0.3:  # More than 30% of spending
                insights.append(
                    "Your recurring expenses make up a significant portion of your spending. "
                    "Consider reviewing subscriptions and recurring bills for potential savings."
                )
            
            # Highlight top recurring expense
            by_merchant = annual_cost.get("by_merchant", [])
            if by_merchant:
                top_recurring = by_merchant[0]
                insights.append(
                    f"Your largest recurring expense is {top_recurring['merchant']} "
                    f"at approximately ₹{top_recurring['estimated_annual_cost']:.2f}/year."
                )
    
    return insights


def generate_recurring_expense_suggestions(db: Session, user_id: int) -> List[str]:
    """
    Generate suggestions for reviewing recurring expenses.
    
    Args:
        db: Database session
        user_id: User ID
    
    Returns:
        List of suggestion strings
    
    Requirements: 19.7
    """
    from app.services.recurring_service import RecurringService
    
    recurring_service = RecurringService(db)
    recurring_summary = recurring_service.get_recurring_summary(user_id)
    
    suggestions = []
    
    recurring_list = recurring_summary.get("recurring_expenses", [])
    analysis = recurring_summary.get("analysis", {})
    
    if not recurring_list:
        return suggestions
    
    # Suggest reviewing high-cost recurring expenses
    annual_cost = recurring_summary.get("annual_cost_estimate", {})
    by_merchant = annual_cost.get("by_merchant", [])
    
    for expense in by_merchant[:3]:  # Top 3 most expensive
        if expense["estimated_annual_cost"] > 1000:  # Significant annual cost
            suggestions.append(
                f"Review your {expense['merchant']} subscription "
                f"(₹{expense['estimated_annual_cost']:.2f}/year) - "
                f"could you find a cheaper alternative?"
            )
    
    # Suggest reviewing total recurring costs
    total_monthly = analysis.get("total_monthly_cost", 0.0)
    if total_monthly > 2000:
        suggestions.append(
            f"Your recurring expenses total ₹{total_monthly:.2f}/month. "
            "Review all subscriptions to identify services you no longer use."
        )
    
    return suggestions
