from sqlalchemy.orm import Session
from app.services.expense_service import create_expense
from app.services.ocr_service import process_receipt_ocr
from app.services.receipt_service import process_receipt_data
from app.utils.file_handler import save_uploaded_file

def run_receipt_workflow(file, db: Session, user_id: int):
    """
    Process receipt upload workflow for a specific user.
    
    Args:
        file: Uploaded file
        db: Database session
        user_id: ID of authenticated user
    
    Returns:
        Dictionary with workflow results
    
    Requirements: 13.3, 13.4
    """
    file_path = save_uploaded_file(file)
    extracted_text = process_receipt_ocr(file_path)
    structured_data = process_receipt_data(extracted_text)
    saved_expense = create_expense(db, structured_data, extracted_text, file_path, user_id)
    return {
        "filename": file.filename,
        "saved_path": file_path,
        "extracted_text": extracted_text,
        "structured_data": structured_data,
        "saved_expense": saved_expense,
    }
