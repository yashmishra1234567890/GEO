from typing import List, Tuple
from src.models import Finding, CategoryScore, CategoryType, FixRecommendation

# Define base weights for categories (Transparent scoring logic)
CATEGORY_WEIGHTS: dict[CategoryType, float] = {
    "AI Readability": 40.0,
    "Entity Clarity": 35.0,
    "Citeability": 25.0
}

def calculate_category_score(findings: List[Finding], max_score: float) -> float:
    """Calculates final score for a category based on findings."""
    current_score = max_score
    for finding in findings:
        current_score += finding.score_impact # score_impact is usually negative (e.g., -10.0)
    
    # Ensure score doesn't drop below 0
    return max(0.0, current_score)

def calculate_overall_score(category_scores: List[CategoryScore]) -> Tuple[float, float]:
    """Sums up category scores to get the overall audit score."""
    overall = sum(cat.score for cat in category_scores)
    max_possible = sum(cat.max_score for cat in category_scores)
    return overall, max_possible

IMPACT_ORDER = {"High": 1, "Medium": 2, "Low": 3}
EFFORT_ORDER = {"Low": 1, "Medium": 2, "High": 3}

def get_priority_actions(findings: List[Finding]) -> List[FixRecommendation]:
    all_fixes = []
    for f in findings:
        all_fixes.extend(f.fixes)
        
    # Sort by Priority (1-5) -> Impact (High->Low) -> Effort (Low->High)
    sorted_fixes = sorted(
        all_fixes, 
        key=lambda x: (x.priority, IMPACT_ORDER.get(x.impact, 4), EFFORT_ORDER.get(x.effort, 4))
    )
    
    seen_actions = set()
    unique_fixes = []
    for fix in sorted_fixes:
        if fix.action not in seen_actions:
            unique_fixes.append(fix)
            seen_actions.add(fix.action)
    return unique_fixes