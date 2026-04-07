from typing import Dict

def calculate_confidence(data: Dict) -> float:
    score = 0.0
    if data.get("merchant"):
        score += 0.30
    if data.get("amount") is not None:
        score += 0.40
    if data.get("expense_date"):
        score += 0.20
    if data.get("category") and data.get("category") != "Others":
        score += 0.10
    return round(score, 2)

def run_validation_agent(data: Dict) -> Dict:
    amount = data.get("amount")
    if amount is not None and amount < 0:
        data["amount"] = None
    data["confidence_score"] = calculate_confidence(data)
    return data
