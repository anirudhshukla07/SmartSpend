"""
Recurring Expense Detection Service Module

Detects recurring expenses and provides analysis of subscription-like spending.
Requirements: 19.1, 19.2, 19.3, 19.4, 19.5, 19.6, 19.7
"""

from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models import Expense
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, List, Optional
import logging
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


class RecurringService:
    """
    Service for detecting and analyzing recurring expenses.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def _calculate_similarity(self, str1: str, str2: str) -> float:
        """
        Calculate similarity between two strings.
        
        Args:
            str1: First string
            str2: Second string
        
        Returns:
            Similarity ratio between 0 and 1
        """
        if not str1 or not str2:
            return 0.0
        return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()
    
    def _are_amounts_similar(self, amount1: float, amount2: float, tolerance: float = 0.15) -> bool:
        """
        Check if two amounts are similar within a tolerance.
        
        Args:
            amount1: First amount
            amount2: Second amount
            tolerance: Tolerance percentage (default 15%)
        
        Returns:
            True if amounts are similar, False otherwise
        """
        if amount1 == 0 or amount2 == 0:
            return amount1 == amount2
        
        diff = abs(amount1 - amount2)
        avg = (amount1 + amount2) / 2
        
        return (diff / avg) <= tolerance
    
    def _calculate_interval_days(self, dates: List[date]) -> Optional[int]:
        """
        Calculate the average interval in days between dates.
        
        Args:
            dates: List of dates sorted in ascending order
        
        Returns:
            Average interval in days or None if not enough data
        """
        if len(dates) < 2:
            return None
        
        intervals = []
        for i in range(1, len(dates)):
            interval = (dates[i] - dates[i-1]).days
            intervals.append(interval)
        
        if not intervals:
            return None
        
        return sum(intervals) // len(intervals)
    
    def _determine_frequency(self, avg_interval: int) -> str:
        """
        Determine frequency label based on average interval.
        
        Args:
            avg_interval: Average interval in days
        
        Returns:
            Frequency label (weekly, monthly, yearly)
        """
        if avg_interval <= 10:  # ~7 days +/- 3
            return "weekly"
        elif avg_interval <= 40:  # ~30 days +/- 10
            return "monthly"
        elif avg_interval <= 100:  # ~90 days +/- 10
            return "quarterly"
        elif avg_interval <= 200:  # ~180 days +/- 20
            return "semi-annually"
        elif avg_interval <= 400:  # ~365 days +/- 35
            return "yearly"
        else:
            return "irregular"
    
    def detect_recurring_expenses(
        self, 
        user_id: int, 
        min_occurrences: int = 3,
        lookback_days: int = 365,
        merchant_similarity_threshold: float = 0.8
    ) -> List[Dict]:
        """
        Detect expenses that occur at regular intervals.
        
        Args:
            user_id: The user's ID
            min_occurrences: Minimum number of occurrences to flag as recurring
            lookback_days: Number of days to look back
            merchant_similarity_threshold: Minimum similarity for merchant matching
        
        Returns:
            List of recurring expense patterns
        
        Requirements: 19.1, 19.2, 19.3
        """
        today = date.today()
        start_date = today - timedelta(days=lookback_days)
        
        # Get all expenses for the user in the lookback period
        expenses = self.db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.expense_date >= start_date,
            Expense.expense_date <= today,
            Expense.merchant.isnot(None),
            Expense.amount.isnot(None)
        ).order_by(Expense.expense_date).all()
        
        if not expenses:
            return []
        
        # Group expenses by similar merchants and amounts
        recurring_groups = {}
        
        for expense in expenses:
            merchant = expense.merchant
            amount = float(expense.amount)
            expense_date = expense.expense_date
            
            # Try to find a matching group
            matched = False
            
            for group_key, group_data in recurring_groups.items():
                group_merchant = group_data["merchant"]
                group_amounts = group_data["amounts"]
                
                # Check merchant similarity
                similarity = self._calculate_similarity(merchant, group_merchant)
                
                if similarity >= merchant_similarity_threshold:
                    # Check if amount is similar to any in the group
                    for group_amount in group_amounts:
                        if self._are_amounts_similar(amount, group_amount):
                            # Add to this group
                            group_data["expenses"].append(expense)
                            group_data["dates"].append(expense_date)
                            group_data["amounts"].append(amount)
                            matched = True
                            break
                
                if matched:
                    break
            
            # Create new group if no match found
            if not matched:
                group_key = f"{merchant}_{amount}"
                recurring_groups[group_key] = {
                    "merchant": merchant,
                    "expenses": [expense],
                    "dates": [expense_date],
                    "amounts": [amount]
                }
        
        # Filter groups with at least min_occurrences
        recurring_patterns = []
        
        for group_key, group_data in recurring_groups.items():
            if len(group_data["expenses"]) >= min_occurrences:
                dates = sorted(group_data["dates"])
                avg_interval = self._calculate_interval_days(dates)
                
                if avg_interval:
                    frequency = self._determine_frequency(avg_interval)
                    avg_amount = sum(group_data["amounts"]) / len(group_data["amounts"])
                    
                    recurring_patterns.append({
                        "merchant": group_data["merchant"],
                        "occurrence_count": len(group_data["expenses"]),
                        "average_amount": round(avg_amount, 2),
                        "frequency": frequency,
                        "average_interval_days": avg_interval,
                        "first_occurrence": dates[0].isoformat(),
                        "last_occurrence": dates[-1].isoformat(),
                        "expense_ids": [exp.id for exp in group_data["expenses"]]
                    })
        
        # Sort by occurrence count (most frequent first)
        recurring_patterns.sort(key=lambda x: x["occurrence_count"], reverse=True)
        
        return recurring_patterns

    def calculate_recurring_analysis(self, user_id: int) -> Dict:
        """
        Calculate average amount and frequency of recurring expenses.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary with recurring expense analysis
        
        Requirements: 19.4
        """
        recurring_expenses = self.detect_recurring_expenses(user_id)
        
        if not recurring_expenses:
            return {
                "total_recurring_expenses": 0,
                "average_amount": 0.0,
                "total_monthly_cost": 0.0,
                "frequency_breakdown": {}
            }
        
        # Calculate totals
        total_amount = sum(exp["average_amount"] for exp in recurring_expenses)
        average_amount = total_amount / len(recurring_expenses)
        
        # Calculate frequency breakdown
        frequency_breakdown = {}
        for exp in recurring_expenses:
            freq = exp["frequency"]
            if freq not in frequency_breakdown:
                frequency_breakdown[freq] = {
                    "count": 0,
                    "total_amount": 0.0
                }
            frequency_breakdown[freq]["count"] += 1
            frequency_breakdown[freq]["total_amount"] += exp["average_amount"]
        
        # Calculate estimated monthly cost
        monthly_cost = 0.0
        for exp in recurring_expenses:
            freq = exp["frequency"]
            amount = exp["average_amount"]
            
            if freq == "weekly":
                monthly_cost += amount * 4.33  # Average weeks per month
            elif freq == "monthly":
                monthly_cost += amount
            elif freq == "quarterly":
                monthly_cost += amount / 3
            elif freq == "semi-annually":
                monthly_cost += amount / 6
            elif freq == "yearly":
                monthly_cost += amount / 12
        
        return {
            "total_recurring_expenses": len(recurring_expenses),
            "average_amount": round(average_amount, 2),
            "total_monthly_cost": round(monthly_cost, 2),
            "frequency_breakdown": frequency_breakdown
        }
    
    def estimate_annual_cost(self, user_id: int) -> Dict:
        """
        Estimate the annual cost of recurring expenses.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary with annual cost estimates
        
        Requirements: 19.5
        """
        recurring_expenses = self.detect_recurring_expenses(user_id)
        
        if not recurring_expenses:
            return {
                "total_annual_cost": 0.0,
                "by_frequency": {},
                "by_merchant": []
            }
        
        total_annual = 0.0
        by_frequency = {}
        by_merchant = []
        
        for exp in recurring_expenses:
            freq = exp["frequency"]
            amount = exp["average_amount"]
            merchant = exp["merchant"]
            
            # Calculate annual cost based on frequency
            if freq == "weekly":
                annual = amount * 52
            elif freq == "monthly":
                annual = amount * 12
            elif freq == "quarterly":
                annual = amount * 4
            elif freq == "semi-annually":
                annual = amount * 2
            elif freq == "yearly":
                annual = amount
            else:
                # For irregular, estimate based on occurrence count and date range
                days_span = (
                    date.fromisoformat(exp["last_occurrence"]) - 
                    date.fromisoformat(exp["first_occurrence"])
                ).days
                if days_span > 0:
                    annual = (amount * exp["occurrence_count"] * 365) / days_span
                else:
                    annual = 0.0
            
            total_annual += annual
            
            # Track by frequency
            if freq not in by_frequency:
                by_frequency[freq] = 0.0
            by_frequency[freq] += annual
            
            # Track by merchant
            by_merchant.append({
                "merchant": merchant,
                "frequency": freq,
                "average_amount": amount,
                "estimated_annual_cost": round(annual, 2)
            })
        
        # Sort by merchant by annual cost
        by_merchant.sort(key=lambda x: x["estimated_annual_cost"], reverse=True)
        
        return {
            "total_annual_cost": round(total_annual, 2),
            "by_frequency": {k: round(v, 2) for k, v in by_frequency.items()},
            "by_merchant": by_merchant
        }
    
    def get_all_recurring_expenses(self, user_id: int) -> List[Dict]:
        """
        Provide a list of all detected recurring expenses.
        
        Args:
            user_id: The user's ID
        
        Returns:
            List of all recurring expense patterns with details
        
        Requirements: 19.6
        """
        return self.detect_recurring_expenses(user_id)
    
    def get_recurring_summary(self, user_id: int) -> Dict:
        """
        Get comprehensive recurring expense summary.
        
        Args:
            user_id: The user's ID
        
        Returns:
            Dictionary with all recurring expense data
        
        Requirements: 19.4, 19.5, 19.6
        """
        recurring_list = self.get_all_recurring_expenses(user_id)
        analysis = self.calculate_recurring_analysis(user_id)
        annual_cost = self.estimate_annual_cost(user_id)
        
        return {
            "recurring_expenses": recurring_list,
            "analysis": analysis,
            "annual_cost_estimate": annual_cost
        }
