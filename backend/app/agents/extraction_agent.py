from app.utils.parser import extract_amount, extract_date, extract_merchant

def run_extraction_agent(raw_text: str) -> dict:
    return {
        "merchant": extract_merchant(raw_text),
        "amount": extract_amount(raw_text),
        "expense_date": extract_date(raw_text),
    }
