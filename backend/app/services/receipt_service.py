"""
Receipt Service Module

Provides LLM-powered receipt parsing that extracts structured expense data from OCR text.
Extracts: merchant, amount, date, category, payment_mode, line_items, tax, subtotal, total, confidence_score

Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6
"""

import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)


def process_receipt_data(raw_text: str) -> dict:
    """
    Process receipt OCR text using LLM to extract structured expense data.
    
    Args:
        raw_text: OCR extracted text from receipt image
    
    Returns:
        Dictionary containing:
        - merchant: str or None
        - amount: float or None (total amount)
        - expense_date: str or None (ISO format date)
        - category: str or None
        - payment_mode: str or None (cash, card, UPI, wallet, other)
        - line_items: list of dicts or None
        - tax_amount: float or None
        - subtotal: float or None
        - time_of_day: str or None (HH:MM:SS format)
        - confidence_score: float (0.0-1.0)
    """
    
    # Create structured prompt for LLM
    system_message = """You are an expert receipt parser. Extract structured data from receipt text.
Return a JSON object with these fields:
- merchant: string (store/restaurant name)
- amount: number (total amount paid)
- date: string (date in YYYY-MM-DD format, or null if not found)
- category: string (one of: Food, Transport, Shopping, Entertainment, Bills, Healthcare, Education, Other)
- payment_mode: string (one of: cash, card, UPI, wallet, other, or null if not found)
- line_items: array of objects with {name: string, quantity: number, price: number} or null
- tax: number (tax amount, or null if not found)
- subtotal: number (amount before tax, or null if not found)
- time: string (time in HH:MM:SS format, or null if not found)

Important:
- Set fields to null if you cannot extract them with confidence
- For category, choose the most appropriate from the list
- For payment_mode, infer from context if possible (e.g., "Cash" in text = "cash")
- Extract line_items only if clearly itemized
- Calculate subtotal from line_items if not explicitly stated
- Ensure amount >= subtotal + tax (if both present)"""

    prompt = f"""Extract structured data from this receipt:

{raw_text}

Return valid JSON only."""

    # Define schema for validation
    schema = {
        "merchant": {"type": "string", "required": False, "nullable": True},
        "amount": {"type": "number", "required": False, "nullable": True},
        "date": {"type": "string", "required": False, "nullable": True},
        "category": {"type": "string", "required": False, "nullable": True},
        "payment_mode": {"type": "string", "required": False, "nullable": True},
        "line_items": {"type": "array", "required": False, "nullable": True},
        "tax": {"type": "number", "required": False, "nullable": True},
        "subtotal": {"type": "number", "required": False, "nullable": True},
        "time": {"type": "string", "required": False, "nullable": True}
    }
    
    # Generate structured output from LLM
    data, error = llm_service.generate_structured_output(
        prompt=prompt,
        schema=schema,
        system_message=system_message,
        temperature=0.3,  # Lower temperature for more consistent extraction
        strict=False  # Allow partial data extraction
    )
    
    # Handle LLM failure
    if error and data is None:
        logger.error(f"LLM parsing failed: {error}")
        return _create_fallback_response(raw_text)
    
    # Log warnings if any
    if error:
        logger.warning(f"LLM parsing warning: {error}")
    
    # Calculate confidence score
    confidence_score = _calculate_confidence_score(data, raw_text)
    
    # Format the response
    result = {
        "merchant": data.get("merchant"),
        "amount": data.get("amount"),
        "expense_date": _parse_date(data.get("date")),
        "category": data.get("category"),
        "payment_mode": data.get("payment_mode"),
        "line_items": data.get("line_items"),
        "tax_amount": data.get("tax"),
        "subtotal": data.get("subtotal"),
        "time_of_day": _parse_time(data.get("time")),
        "confidence_score": confidence_score
    }
    
    logger.info(f"Receipt parsed successfully. Confidence: {confidence_score:.2f}")
    return result


def _calculate_confidence_score(data: Dict[str, Any], raw_text: str) -> float:
    """
    Calculate confidence score (0.0-1.0) based on extraction quality.
    
    Scoring criteria:
    - Merchant found: +0.20
    - Amount found: +0.25
    - Date found: +0.15
    - Category found: +0.10
    - Payment mode found: +0.10
    - Line items found: +0.10
    - Tax found: +0.05
    - Subtotal found: +0.05
    
    Args:
        data: Extracted data dictionary
        raw_text: Original OCR text
    
    Returns:
        Confidence score between 0.0 and 1.0
    """
    score = 0.0
    
    # Check each field and add to score
    if data.get("merchant"):
        score += 0.20
    
    if data.get("amount") is not None:
        score += 0.25
    
    if data.get("date"):
        score += 0.15
    
    if data.get("category"):
        score += 0.10
    
    if data.get("payment_mode"):
        score += 0.10
    
    if data.get("line_items"):
        score += 0.10
    
    if data.get("tax") is not None:
        score += 0.05
    
    if data.get("subtotal") is not None:
        score += 0.05
    
    # Ensure score is between 0.0 and 1.0
    return min(max(score, 0.0), 1.0)


def _parse_date(date_str: Optional[str]) -> Optional[str]:
    """
    Parse and validate date string.
    
    Args:
        date_str: Date string in various formats
    
    Returns:
        ISO format date string (YYYY-MM-DD) or None
    """
    if not date_str:
        return None
    
    # Try to parse various date formats
    date_formats = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%d-%m-%Y",
        "%Y/%m/%d",
        "%d.%m.%Y",
        "%B %d, %Y",
        "%b %d, %Y",
        "%d %B %Y",
        "%d %b %Y"
    ]
    
    for fmt in date_formats:
        try:
            parsed_date = datetime.strptime(date_str, fmt)
            return parsed_date.strftime("%Y-%m-%d")
        except ValueError:
            continue
    
    logger.warning(f"Could not parse date: {date_str}")
    return None


def _parse_time(time_str: Optional[str]) -> Optional[str]:
    """
    Parse and validate time string.
    
    Args:
        time_str: Time string in various formats
    
    Returns:
        Time string in HH:MM:SS format or None
    """
    if not time_str:
        return None
    
    # Try to parse various time formats
    time_formats = [
        "%H:%M:%S",
        "%H:%M",
        "%I:%M:%S %p",
        "%I:%M %p"
    ]
    
    for fmt in time_formats:
        try:
            parsed_time = datetime.strptime(time_str, fmt)
            return parsed_time.strftime("%H:%M:%S")
        except ValueError:
            continue
    
    logger.warning(f"Could not parse time: {time_str}")
    return None


def _create_fallback_response(raw_text: str) -> dict:
    """
    Create a fallback response when LLM parsing fails completely.
    
    Args:
        raw_text: Original OCR text
    
    Returns:
        Dictionary with null values and low confidence score
    """
    logger.warning("Using fallback response due to LLM failure")
    
    return {
        "merchant": None,
        "amount": None,
        "expense_date": None,
        "category": None,
        "payment_mode": None,
        "line_items": None,
        "tax_amount": None,
        "subtotal": None,
        "time_of_day": None,
        "confidence_score": 0.0
    }
