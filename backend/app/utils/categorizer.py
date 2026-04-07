from typing import Optional

CATEGORY_KEYWORDS = {
    "Groceries": ["dmart", "reliance fresh", "big bazaar", "more", "supermarket", "grocery"],
    "Food": ["zomato", "swiggy", "restaurant", "cafe", "pizza", "burger", "food"],
    "Travel": ["uber", "ola", "rapido", "metro", "irctc", "flight", "travel"],
    "Shopping": ["amazon", "flipkart", "myntra", "shopping", "mall"],
    "Healthcare": ["apollo", "pharmacy", "hospital", "clinic", "medical"],
    "Utilities": ["electricity", "water bill", "internet", "broadband", "mobile recharge"],
}

def categorize_expense(merchant: Optional[str], text: str) -> str:
    search_text = f"{merchant or ''} {text}".lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in search_text:
                return category
    return "Others"
