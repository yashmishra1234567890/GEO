# ==========================================
# FETCHER SETTINGS
# ==========================================
FETCH_TIMEOUT = 15
MAX_RETRIES = 3

# ==========================================
# EXTRACTOR SETTINGS
# ==========================================
MIN_PARAGRAPH_LENGTH = 40
MAX_RAW_TEXT_LENGTH = 15000

# ==========================================
# AI READABILITY CHECK
# ==========================================
AI_READABILITY = {
    # --- Deductions ---
    "H1_MISSING_DEDUCTION": 10.0,
    "H1_MULTIPLE_DEDUCTION": 5.0,
    "HIERARCHY_DEDUCTION": 8.0,
    "TITLE_DEDUCTION": 5.0,
    "META_DEDUCTION": 5.0,
    "CONTENT_LENGTH_DEDUCTION": 5.0,
    "SEMANTIC_DEDUCTION": 3.0,
    "PARAGRAPH_QUALITY_DEDUCTION": 4.0,

    # --- Thresholds ---
    "MIN_TITLE_LENGTH": 10,
    "MIN_META_LENGTH": 50,
    "MIN_WORD_COUNT": 150,
    "TINY_PARAGRAPH_CHARS": 20,
    "HUGE_PARAGRAPH_CHARS": 1000,
    "TINY_PARAGRAPH_RATIO": 0.5,  # >50% tiny paragraphs = problem

    # --- Bad title keywords ---
    "BAD_TITLES": ["home", "welcome", "untitled", "index", "default"],
}

# ==========================================
# SCORING WEIGHTS
# ==========================================
CATEGORY_WEIGHTS = {
    "AI Readability": 40.0,
    "Entity Clarity": 35.0,
    "Citeability": 25.0,
}