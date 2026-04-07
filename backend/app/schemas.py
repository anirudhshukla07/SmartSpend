from datetime import date, datetime, time
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, field_validator
import re

class ExpenseBase(BaseModel):
    merchant: Optional[str] = None
    amount: Optional[Decimal] = None
    expense_date: Optional[date] = None
    category: Optional[str] = None
    payment_mode: Optional[str] = None
    tax_amount: Optional[Decimal] = None
    subtotal: Optional[Decimal] = None
    items_json: Optional[str] = None
    is_anomalous: bool = False
    time_of_day: Optional[time] = None
    raw_text: Optional[str] = None
    file_path: Optional[str] = None
    confidence_score: Optional[Decimal] = None

class ExpenseResponse(ExpenseBase):
    id: int
    user_id: Optional[int] = None
    created_at: datetime
    needs_review: bool = False  # Computed field for low-confidence expenses
    model_config = ConfigDict(from_attributes=True)
    
    @classmethod
    def from_orm_with_review_flag(cls, expense):
        """Create ExpenseResponse with needs_review flag based on confidence_score."""
        data = {
            "id": expense.id,
            "user_id": expense.user_id,
            "merchant": expense.merchant,
            "amount": expense.amount,
            "expense_date": expense.expense_date,
            "category": expense.category,
            "payment_mode": expense.payment_mode,
            "tax_amount": expense.tax_amount,
            "subtotal": expense.subtotal,
            "items_json": expense.items_json,
            "is_anomalous": expense.is_anomalous,
            "time_of_day": expense.time_of_day,
            "raw_text": expense.raw_text,
            "file_path": expense.file_path,
            "confidence_score": expense.confidence_score,
            "created_at": expense.created_at,
            "needs_review": float(expense.confidence_score or 0) < 0.7  # Flag if confidence < 0.7
        }
        return cls(**data)

class StructuredExpenseData(BaseModel):
    merchant: Optional[str] = None
    amount: Optional[float] = None
    expense_date: Optional[str] = None
    category: Optional[str] = None
    payment_mode: Optional[str] = None
    tax_amount: Optional[float] = None
    subtotal: Optional[float] = None
    items: Optional[List[dict]] = None
    time_of_day: Optional[str] = None
    confidence_score: Optional[float] = None

class UploadAndSaveResponse(BaseModel):
    filename: str
    saved_path: str
    extracted_text: str
    structured_data: StructuredExpenseData
    saved_expense: ExpenseResponse

class CategorySummaryItem(BaseModel):
    category: str
    total: float

class MonthlySummaryItem(BaseModel):
    month: str
    total: float

class TotalSpendingResponse(BaseModel):
    total_spending: float

class CategorySummaryResponse(BaseModel):
    categories: List[CategorySummaryItem]

class MonthlySummaryResponse(BaseModel):
    months: List[MonthlySummaryItem]

class SignupRequest(BaseModel):
    name: str
    email: str
    password: str
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v: str) -> str:
        """
        Validate password requirements:
        - Minimum 8 characters
        - At least 1 uppercase letter
        - At least 1 lowercase letter
        - At least 1 number
        
        Requirements: 13.2
        """
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least 1 uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least 1 lowercase letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least 1 number')
        return v

class LoginRequest(BaseModel):
    email: str
    password: str

class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str

class ChatRequest(BaseModel):
    query: str
    conversation_history: Optional[List[ChatMessage]] = None

class ChatResponse(BaseModel):
    response: str

class BudgetCreate(BaseModel):
    category: str
    monthly_limit: Decimal
    start_date: date

class BudgetUpdate(BaseModel):
    category: Optional[str] = None
    monthly_limit: Optional[Decimal] = None
    start_date: Optional[date] = None

class BudgetResponse(BaseModel):
    id: int
    user_id: int
    category: str
    monthly_limit: Decimal
    start_date: date
    used_amount: Decimal
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class BudgetProgressResponse(BaseModel):
    id: int
    user_id: int
    category: str
    monthly_limit: Decimal
    start_date: date
    used_amount: Decimal
    remaining_amount: Decimal
    percentage_used: float
    projected_month_end_usage: float
    color_status: str  # green, yellow, orange, red
    days_remaining: int
    created_at: datetime
    updated_at: datetime

class AnomalyResponse(BaseModel):
    id: int
    expense_id: int
    anomaly_type: str
    severity: str
    reason: str
    is_dismissed: bool
    is_acknowledged: bool
    created_at: datetime
    expense: Optional[ExpenseResponse] = None
    model_config = ConfigDict(from_attributes=True)

class AnomalyActionResponse(BaseModel):
    message: str
    anomaly: AnomalyResponse

class DashboardSummaryResponse(BaseModel):
    total_spending: float
    anomaly_count: int
    top_categories: List[CategorySummaryItem]

class PredictionConfidence(BaseModel):
    confidence_level: str
    days_of_data: int
    reason: str

class MonthEndPrediction(BaseModel):
    current_month_total: float
    average_daily_spending: float
    days_remaining: int
    month_end_total: float

class CategoryPace(BaseModel):
    category: str
    current_spending: float
    daily_pace: float
    projected_month_end: float

class CategoryExceeding(BaseModel):
    category: str
    projected_spending: float
    budget_limit: float
    excess_amount: float

class CategoryPredictions(BaseModel):
    category_paces: List[CategoryPace]
    highest_pace_category: Optional[CategoryPace]
    categories_exceeding_budget: List[CategoryExceeding]

class WeeklyPrediction(BaseModel):
    last_7_days_total: float
    last_7_days_average: float
    next_week_estimated_spend: float

class PredictionsResponse(BaseModel):
    month_end_prediction: MonthEndPrediction
    category_predictions: CategoryPredictions
    weekly_prediction: WeeklyPrediction
    confidence: PredictionConfidence

class CoachSummaryResponse(BaseModel):
    total_spending: float
    anomaly_count: int
    top_categories: List[CategorySummaryItem]
    predictions: PredictionsResponse


class HealthScoreComponents(BaseModel):
    budget_adherence_score: float
    category_balance_score: float
    spending_stability_score: float
    savings_potential_score: float
    anomaly_control_score: float

class HealthScoreTrend(BaseModel):
    date: str
    total_score: float

class HealthScoreTrends(BaseModel):
    weekly_trend: List[HealthScoreTrend]
    monthly_trend: List[HealthScoreTrend]
    weekly_direction: str  # up, down, stable
    monthly_direction: str  # up, down, stable

class HealthScoreResponse(BaseModel):
    total_score: float
    components: HealthScoreComponents
    score_date: str
    warning: Optional[str] = None
    trends: Optional[HealthScoreTrends] = None

class SpendingTrendItem(BaseModel):
    date: str
    total: float

class SpendingTrendsResponse(BaseModel):
    trends: List[SpendingTrendItem]


class CategoryBreakdownItem(BaseModel):
    category: str
    total: float
    percentage: float

class CategoryBreakdownResponse(BaseModel):
    categories: List[CategoryBreakdownItem]


class WeekdayWeekendResponse(BaseModel):
    weekday_total: float
    weekend_total: float
    weekday_average: float
    weekend_average: float
    weekday_count: int
    weekend_count: int


class MonthComparisonResponse(BaseModel):
    current_month: str
    current_month_total: float
    previous_month: str
    previous_month_total: float
    difference: float
    percentage_change: float


class TimeDistributionItem(BaseModel):
    hour: int
    total: float

class TimeDistributionResponse(BaseModel):
    distribution: List[TimeDistributionItem]

