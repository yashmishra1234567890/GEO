import re

GENERIC_WORDS = {
    "inc", "corp", "llc", "ltd", "company", "welcome", "home", 
    "official", "website", "the", "a", "an", "and", "or"
}

def normalize_brand_name(text: str) -> str:
    """Extracts the core brand name by removing generic corporate words."""
    if not text: return ""
    words = re.findall(r'\w+', text.lower())
    core_words = [w for w in words if w not in GENERIC_WORDS and len(w) > 2]
    return " ".join(core_words)