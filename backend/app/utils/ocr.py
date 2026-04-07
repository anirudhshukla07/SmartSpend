import easyocr

reader = easyocr.Reader(["en"], gpu=False)

def extract_text_from_image(file_path: str) -> str:
    results = reader.readtext(file_path, detail=0)
    return "\n".join(results).strip()
