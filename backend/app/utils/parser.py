import re
from datetime import datetime
from typing import Optional

def extract_merchant(text: str) -> Optional[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return None
    merchant = lines[0]
    if merchant.lower() in ["invoice", "receipt", "tax invoice", "bill"]:
        return None
    return merchant

def extract_amount(text: str) -> Optional[float]:
    for line in text.splitlines():
        match = re.search(r"(?:grand\s*total|total\s*amount|amount\s*paid|net\s*amount|total)\D*([0-9]+(?:\.[0-9]{1,2})?)", line.lower(), re.IGNORECASE)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                pass
    values = []
    for amt in re.findall(r"\b\d+(?:\.\d{1,2})\b", text):
        try:
            values.append(float(amt))
        except ValueError:
            pass
    return max(values) if values else None

def extract_date(text: str) -> Optional[str]:
    patterns = [
        r"\b(\d{2}/\d{2}/\d{4})\b",
        r"\b(\d{2}-\d{2}-\d{4})\b",
        r"\b(\d{4}-\d{2}-\d{2})\b",
        r"\b(\d{2}/\d{2}/\d{2})\b",
        r"\b(\d{2}-\d{2}-\d{2})\b",
    ]
    formats = [
        "%d/%m/%Y", "%m/%d/%Y",
        "%d-%m-%Y", "%m-%d-%Y",
        "%Y-%m-%d",
        "%d/%m/%y", "%m/%d/%y",
        "%d-%m-%y", "%m-%d-%y",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            raw = match.group(1)
            for fmt in formats:
                try:
                    return datetime.strptime(raw, fmt).date().isoformat()
                except ValueError:
                    continue
    return None
