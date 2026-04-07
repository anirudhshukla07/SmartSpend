from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.database import Base, engine
from app.routes.analytics import router as analytics_router
from app.routes.anomalies import router as anomalies_router
from app.routes.auth import router as auth_router
from app.routes.budgets import router as budgets_router
from app.routes.category import router as category_router
from app.routes.chatbot import router as chatbot_router
from app.routes.coach import router as coach_router
from app.routes.expenses import router as expenses_router
from app.routes.export import router as export_router
from app.routes.health_score import router as health_score_router
from app.routes.recurring import router as recurring_router
from app.routes.upload import router as upload_router
from app.middleware.rate_limit import limiter, rate_limit_exceeded_handler
import app.models  # noqa

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Smart Spend Fullstack Backend",
    description="Backend with OCR, analytics, chatbot, and session-based auth",
    version="1.0.0",
)

# Add rate limiting state
app.state.limiter = limiter

# Add rate limit exceeded exception handler
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload_router)
app.include_router(expenses_router)
app.include_router(budgets_router)
app.include_router(anomalies_router)
app.include_router(analytics_router)
app.include_router(category_router)
app.include_router(coach_router)
app.include_router(chatbot_router)
app.include_router(health_score_router)
app.include_router(recurring_router)
app.include_router(export_router)
app.include_router(auth_router)

@app.get("/")
def home():
    return {"message": "Backend is running successfully"}

@app.get("/health")
def health():
    return {"status": "ok"}
