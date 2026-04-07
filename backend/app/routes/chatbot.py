from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from app.agents.query_agent import handle_query
from app.database import get_db
from app.schemas import ChatRequest, ChatResponse
from app.auth import get_current_user
from app.models import User
from app.middleware.rate_limit import limiter

router = APIRouter(prefix="/chatbot", tags=["Chatbot"])

@router.post("/", response_model=ChatResponse)
@limiter.limit("20/minute")  # Limit chatbot queries to prevent LLM API abuse
def chatbot_query(
    request: Request,
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Process chatbot query for authenticated user.
    Requirements: 13.3, 13.4, 13.8
    """
    return ChatResponse(response=handle_query(db, payload.query, current_user.id))
