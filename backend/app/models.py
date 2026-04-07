from sqlalchemy import Column, Integer, String, Date, Text, DateTime, Numeric, ForeignKey, Boolean, Time
from sqlalchemy.sql import func
from app.database import Base

class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    merchant = Column(String(255), nullable=True)
    amount = Column(Numeric(10, 2), nullable=True)
    expense_date = Column(Date, nullable=True)
    category = Column(String(100), nullable=True)
    payment_mode = Column(String(50), nullable=True)  # cash, card, UPI, wallet, other
    tax_amount = Column(Numeric(10, 2), nullable=True)
    subtotal = Column(Numeric(10, 2), nullable=True)
    items_json = Column(Text, nullable=True)  # JSON string for line items
    is_anomalous = Column(Boolean, default=False, nullable=False)
    time_of_day = Column(Time, nullable=True)
    raw_text = Column(Text, nullable=True)
    file_path = Column(Text, nullable=True)
    confidence_score = Column(Numeric(4, 2), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=True)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(Text, nullable=False)
    last_login = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    session_token = Column(Text, unique=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_activity = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class Budget(Base):
    __tablename__ = "budgets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(100), nullable=False, index=True)
    monthly_limit = Column(Numeric(10, 2), nullable=False)
    start_date = Column(Date, nullable=False)
    used_amount = Column(Numeric(10, 2), default=0.0, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class Anomaly(Base):
    __tablename__ = "anomalies"

    id = Column(Integer, primary_key=True, index=True)
    expense_id = Column(Integer, ForeignKey("expenses.id", ondelete="CASCADE"), nullable=False, index=True)
    anomaly_type = Column(String(50), nullable=False)  # amount-based, time-based, merchant-based
    severity = Column(String(20), nullable=False)  # low, medium, high
    reason = Column(Text, nullable=False)
    is_dismissed = Column(Boolean, default=False, nullable=False)
    is_acknowledged = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    prediction_date = Column(Date, nullable=False, index=True)
    prediction_type = Column(String(50), nullable=False)  # month_end, weekly, category
    predicted_amount = Column(Numeric(10, 2), nullable=False)
    actual_amount = Column(Numeric(10, 2), nullable=True)
    error_amount = Column(Numeric(10, 2), nullable=True)
    error_percentage = Column(Numeric(5, 2), nullable=True)
    category = Column(String(100), nullable=True)  # For category-specific predictions
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class HealthScore(Base):
    __tablename__ = "health_scores"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    score_date = Column(Date, nullable=False, index=True)
    total_score = Column(Numeric(5, 2), nullable=False)  # 0-100
    budget_adherence_score = Column(Numeric(5, 2), nullable=False)  # 0-25
    category_balance_score = Column(Numeric(5, 2), nullable=False)  # 0-20
    spending_stability_score = Column(Numeric(5, 2), nullable=False)  # 0-20
    savings_potential_score = Column(Numeric(5, 2), nullable=False)  # 0-20
    anomaly_control_score = Column(Numeric(5, 2), nullable=False)  # 0-15
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AuthLog(Base):
    __tablename__ = "auth_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    email = Column(String(150), nullable=False, index=True)
    action = Column(String(50), nullable=False)  # login, signup, logout
    success = Column(Boolean, nullable=False)
    ip_address = Column(String(45), nullable=True)  # IPv6 max length is 45
    user_agent = Column(Text, nullable=True)
    failure_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

