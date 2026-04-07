from fastapi import APIRouter, Depends, HTTPException, Request, Response, Header
from sqlalchemy.orm import Session
from sqlalchemy.sql import func
from typing import Optional
from app.auth import create_session_token, hash_password, verify_password
from app.database import get_db
from app.models import User, UserSession
from app.schemas import LoginRequest, SignupRequest
from app.middleware.rate_limit import limiter
from app.services.auth_log_service import log_auth_attempt

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.post("/signup")
@limiter.limit("5/minute")  # Stricter limit for signup to prevent spam
def signup(request: Request, payload: SignupRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        # Log failed signup attempt
        log_auth_attempt(
            db=db,
            request=request,
            email=payload.email,
            action="signup",
            success=False,
            failure_reason="Email already exists"
        )
        raise HTTPException(status_code=400, detail="Email already exists")
    
    user = User(name=payload.name, email=payload.email, password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Log successful signup
    log_auth_attempt(
        db=db,
        request=request,
        email=payload.email,
        action="signup",
        success=True,
        user_id=user.id
    )
    
    return {"message": "User created successfully", "user_id": user.id}

@router.post("/login")
@limiter.limit("10/minute")  # Stricter limit for login to prevent brute force attacks
def login(request: Request, payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        # Log failed login attempt
        log_auth_attempt(
            db=db,
            request=request,
            email=payload.email,
            action="login",
            success=False,
            user_id=user.id if user else None,
            failure_reason="Invalid credentials"
        )
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Update last_login timestamp
    user.last_login = func.now()
    
    token = create_session_token()
    session = UserSession(user_id=user.id, session_token=token)
    db.add(session)
    db.commit()
    
    # Log successful login
    log_auth_attempt(
        db=db,
        request=request,
        email=payload.email,
        action="login",
        success=True,
        user_id=user.id
    )
    
    response.set_cookie(key="session_token", value=token, httponly=True, samesite="lax")
    return {"message": "Login successful", "session_token": token}

@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get("session_token")
    user_id = None
    email = "unknown"
    
    if token:
        session = db.query(UserSession).filter(UserSession.session_token == token).first()
        if session:
            user = db.query(User).filter(User.id == session.user_id).first()
            if user:
                user_id = user.id
                email = user.email
            
            # Delete the session
            db.query(UserSession).filter(UserSession.session_token == token).delete()
            db.commit()
    
    # Log logout event
    log_auth_attempt(
        db=db,
        request=request,
        email=email,
        action="logout",
        success=True,
        user_id=user_id
    )
    
    response.delete_cookie("session_token")
    return {"message": "Logged out"}

@router.get("/me")
def me(request: Request, authorization: Optional[str] = Header(None), db: Session = Depends(get_db)):
    """
    Get current user info. Supports both cookie and header-based authentication.
    """
    token = None
    
    # Try to get token from Authorization header first
    if authorization:
        token = authorization
        if authorization.startswith("Bearer "):
            token = authorization[7:]
    
    # Fall back to cookie if no header
    if not token:
        token = request.cookies.get("session_token")
    
    if not token:
        raise HTTPException(status_code=401, detail="Not logged in")
    
    session = db.query(UserSession).filter(UserSession.session_token == token).first()
    if not session:
        raise HTTPException(status_code=401, detail="Invalid session")
    
    user = db.query(User).filter(User.id == session.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"id": user.id, "name": user.name, "email": user.email}
