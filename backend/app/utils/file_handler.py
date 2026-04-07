import os
import uuid
from fastapi import UploadFile
from app.config import UPLOAD_DIR

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}

def ensure_upload_dir():
    os.makedirs(UPLOAD_DIR, exist_ok=True)

def validate_file_extension(filename: str):
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("Only .jpg, .jpeg, and .png files are allowed")

def save_uploaded_file(file: UploadFile) -> str:
    ensure_upload_dir()
    validate_file_extension(file.filename)
    ext = os.path.splitext(file.filename)[1].lower()
    unique_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_name)
    with open(file_path, "wb") as buffer:
        buffer.write(file.file.read())
    return file_path
