import bcrypt
import uuid
from fastapi import Depends, HTTPException, Header
from sqlalchemy.orm import Session
from sqlalchemy.sql import func
from typing import Optional
from datetime import datetime, timedelta
from app.database import get_db
from app.models import User, UserSession

# Session expiry: 7 days of inactivity
SESSION_EXPIRY_DAYS = 7

def hash_password(password: str) -> str:
    """Hash password using bcrypt with cost factor 12"""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    """Verify password against bcrypt hash"""
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_session_token() -> str:
    return str(uuid.uuid4())

def get_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> User:
    """
    Get the current authenticated user from session token.
    Validates session token and checks for expiry (7 days of inactivity).
    Updates last_activity timestamp on successful validation.
    
    Args:
        authorization: Authorization header containing session token
        db: Database session
    
    Returns:
        User object
    
    Raises:
        HTTPException: If authentication fails or session expired
    """
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header missing")
    
    # Extract token from "Bearer <token>" format
    token = authorization
    if authorization.startswith("Bearer "):
        token = authorization[7:]
    
    # Find session
    session = db.query(UserSession).filter(UserSession.session_token == token).first()
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired session token")
    
    # Check session expiry (7 days of inactivity)
    expiry_threshold = datetime.utcnow() - timedelta(days=SESSION_EXPIRY_DAYS)
    
    # Handle both timezone-aware and timezone-naive datetimes
    last_activity = session.last_activity
    if last_activity.tzinfo is not None:
        # If last_activity is timezone-aware, make expiry_threshold aware too
        from datetime import timezone
        expiry_threshold = expiry_threshold.replace(tzinfo=timezone.utc)
    
    if last_activity < expiry_threshold:
        # Session expired, delete it
        db.delete(session)
        db.commit()
        raise HTTPException(status_code=401, detail="Session expired due to inactivity")
    
    # Update last_activity timestamp
    session.last_activity = datetime.utcnow()
    db.commit()
    
    # Get user
    user = db.query(User).filter(User.id == session.user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user
