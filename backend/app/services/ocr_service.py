from app.utils.ocr import extract_text_from_image

def process_receipt_ocr(file_path: str) -> str:
    return extract_text_from_image(file_path)
