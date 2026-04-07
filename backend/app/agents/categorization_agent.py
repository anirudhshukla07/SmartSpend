from app.utils.categorizer import categorize_expense

def run_categorization_agent(merchant: str, raw_text: str) -> str:
    return categorize_expense(merchant, raw_text)
