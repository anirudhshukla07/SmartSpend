from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session
from app.database import get_db
from app.orchestrator.workflow_manager import run_receipt_workflow
from app.schemas import StructuredExpenseData, UploadAndSaveResponse, ExpenseResponse
from app.auth import get_current_user
from app.models import User
from app.middleware.rate_limit import limiter

router = APIRouter(prefix="/upload", tags=["Upload"])

@router.post("/receipt", response_model=UploadAndSaveResponse)
@limiter.limit("10/minute")  # Limit receipt uploads to prevent OCR/LLM API abuse
async def upload_receipt(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Upload and process a receipt for the authenticated user.
    Requirements: 13.3, 13.4
    """
    try:
        result = run_receipt_workflow(file, db, current_user.id)
        # Convert saved_expense to ExpenseResponse with needs_review flag
        expense_response = ExpenseResponse.from_orm_with_review_flag(result["saved_expense"])
        
        return UploadAndSaveResponse(
            filename=result["filename"],
            saved_path=result["saved_path"],
            extracted_text=result["extracted_text"],
            structured_data=StructuredExpenseData(**result["structured_data"]),
            saved_expense=expense_response,
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Receipt processing failed: {str(e)}")
