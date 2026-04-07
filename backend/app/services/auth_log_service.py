"""
Authentication Logging Service
Logs all authentication attempts for security and audit purposes
Requirements: 13.7
"""

from sqlalchemy.orm import Session
from fastapi import Request
from app.models import AuthLog
from typing import Optional


def get_client_ip(request: Request) -> Optional[str]:
    """
    Extract client IP address from request.
    Handles X-Forwarded-For header for proxied requests.
    """
    # Check for X-Forwarded-For header (for proxied requests)
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # X-Forwarded-For can contain multiple IPs, take the first one
        return forwarded_for.split(",")[0].strip()
    
    # Check for X-Real-IP header
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()
    
    # Fall back to direct client IP
    if request.client:
        return request.client.host
    
    return None


def get_user_agent(request: Request) -> Optional[str]:
    """Extract user agent string from request headers."""
    return request.headers.get("User-Agent")


def log_auth_attempt(
    db: Session,
    request: Request,
    email: str,
    action: str,
    success: bool,
    user_id: Optional[int] = None,
    failure_reason: Optional[str] = None
) -> None:
    """
    Log an authentication attempt.
    
    Args:
        db: Database session
        request: FastAPI request object
        email: User email address
        action: Authentication action (login, signup, logout)
        success: Whether the action was successful
        user_id: User ID (if available)
        failure_reason: Reason for failure (if applicable)
    """
    ip_address = get_client_ip(request)
    user_agent = get_user_agent(request)
    
    auth_log = AuthLog(
        user_id=user_id,
        email=email,
        action=action,
        success=success,
        ip_address=ip_address,
        user_agent=user_agent,
        failure_reason=failure_reason
    )
    
    db.add(auth_log)
    db.commit()
