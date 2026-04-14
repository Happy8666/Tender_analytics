import re

def clean_inn(inn: str) -> str:
    """Removes non-digit characters from INN."""
    return re.sub(r"\D", "", inn)

def validate_company_name(name: str) -> bool:
    """Basic validation for company name."""
    return len(name.strip()) > 2
