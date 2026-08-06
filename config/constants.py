# ==========================================
# FETCHER SETTINGS
# ==========================================
FETCH_TIMEOUT = 15
MAX_RETRIES = 3
MAX_REDIRECTS = 5
ALLOWED_CONTENT_TYPES = ['text/html', 'application/xhtml+xml']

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


# ==========================================
# CITEABILITY CHECK
# ==========================================
CITEABILITY = {
    # --- Deductions ---
    "LIST_DEDUCTION": 5.0,
    "TABLE_DEDUCTION": 5.0,
    "FAQ_DEDUCTION": 6.0,
    "FACT_DEDUCTION": 5.0,
    "DEFINITION_DEDUCTION": 4.0,
    "CHUNK_DEDUCTION": 4.0,
    "DUPLICATE_DEDUCTION": 3.0,
    "SOURCE_DENSITY_DEDUCTION": 5.0,

    # --- Thresholds ---
    "MIN_FACT_COUNT": 5,
    "MIN_LISTS": 1,
    "MIN_TABLES": 1,
    "FAQ_KEYWORDS": ["faq", "frequently asked questions", "common questions", "q&a", "got questions"],
    
    # Regex patterns for facts and definitions
    "FACT_PATTERNS": [
        r'\b\d+(?:\.\d+)?%',       # Percentages (25%)
        r'\b\d{4}\b',              # Years (2022)
        r'\b\d+\+',                # Quantities (500+)
        r'\$\d+',                  # Currency ($100)
        r'\b\d+(?:,\d+)+\b'        # Large numbers (10,000)
    ],
    "DEFINITION_PATTERNS": [
        r'what is [a-z\s]+\?',     # "What is X?"
        r'[A-Z][a-zA-Z\s]+ is (a|an|the) ' # "X is a Y"
    ]
}
# ==========================================
# ENTITY CLARITY CHECK
# ==========================================
ENTITY_CLARITY = {
    # --- Deductions ---
    "BUSINESS_NAME_DEDUCTION": 5.0,
    "CONTACT_INFO_DEDUCTION": 8.0,
    "ABOUT_CONTENT_DEDUCTION": 4.0,
    "SCHEMA_DEDUCTION": 5.0,
    "LOCATION_DEDUCTION": 3.0,
}
