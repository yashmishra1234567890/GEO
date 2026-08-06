import time
from typing import List, Optional
from src.models import PageData, Finding, CategoryScore, AuditResult, ExecutiveSummary
from src.checks.base import BaseCheck
from src.checks.ai_readability import AIReadabilityCheck
from src.checks.entity_clarity import EntityClarityCheck
from src.checks.citeability import CiteabilityCheck
from src.scoring.engine import CATEGORY_WEIGHTS, calculate_category_score, calculate_overall_score, get_priority_actions
from src.fetcher import fetch_page
from src.extractor import extract_page_data


def run_audit(url: str, use_llm: bool = True) -> AuditResult:
    """
    Main orchestrator for the GEO Audit.
    
    Args:
        url: The URL to audit
        use_llm: Whether to use LLM for generating executive summary
        
    Returns:
        AuditResult with scores, findings, and summary
    """
    start_time = time.time()
    
    # 1. Fetch page
    fetch_result = fetch_page(url)
    
    # 2. Extract page data
    page = extract_page_data(fetch_result)
    
    # 3. Handle fetch/extract errors
    errors: List[str] = []
    if fetch_result.error:
        errors.append(f"Fetch error: {fetch_result.error}")
    if page.error_message:
        errors.append(f"Extraction error: {page.error_message}")
    
    pages: List[PageData] = [page]
    
    # 4. Initialize Checks
    checks: List[BaseCheck] = [
        AIReadabilityCheck(), 
        EntityClarityCheck(), 
        CiteabilityCheck()
    ]
    
    # 5. Run Checks & Group Findings by Category
    all_findings: List[Finding] = []
    for check in checks:
        try:
            findings = check.run(pages)
            all_findings.extend(findings)
        except Exception as e:
            errors.append(f"Check {check.name} failed: {str(e)}")
    
    # 6. Calculate Scores
    category_scores: List[CategoryScore] = []
    for category_name, max_score in CATEGORY_WEIGHTS.items():
        cat_findings = [f for f in all_findings if f.category == category_name]
        final_score = calculate_category_score(cat_findings, max_score)
        
        category_scores.append(
            CategoryScore(
                name=category_name,
                weight=max_score,
                score=final_score,
                findings=cat_findings
            )
        )
    
    overall_score, max_possible_score = calculate_overall_score(category_scores)
    
    # 7. Generate Executive Summary
    priority_actions = get_priority_actions(all_findings)
    summary = _generate_summary(overall_score, max_possible_score, category_scores, priority_actions, use_llm)
    
    return AuditResult(
        url=url,
        overall_score=overall_score,
        max_possible_score=max_possible_score,
        category_scores=category_scores,
        executive_summary=summary,
        pages_analyzed=pages,
        errors=errors,
        duration_seconds=time.time() - start_time
    )


def _generate_summary(
    overall_score: float,
    max_score: float,
    category_scores: List[CategoryScore],
    priority_actions: list,
    use_llm: bool
) -> ExecutiveSummary:
    """Generate executive summary from audit results."""
    pct = (overall_score / max_score * 100) if max_score > 0 else 0
    
    # Determine overall message based on score
    if pct >= 80:
        overall_message = "Your site is well-optimized for AI search engines."
    elif pct >= 60:
        overall_message = "Your site has good foundations but needs improvements."
    else:
        overall_message = "Your site needs significant work to be AI-search ready."
    
    # Identify strengths and weaknesses
    strengths = []
    weaknesses = []
    for cat in category_scores:
        cat_pct = (cat.score / cat.weight * 100) if cat.weight > 0 else 0
        if cat_pct >= 80:
            strengths.append(f"{cat.name}: {round(cat_pct)}%")
        elif cat_pct < 60:
            weaknesses.append(f"{cat.name}: {round(cat_pct)}%")
    
    # Next steps from priority actions
    next_steps = [action.action for action in priority_actions[:5]]
    
    return ExecutiveSummary(
        overall_message=overall_message,
        strengths=strengths,
        weaknesses=weaknesses,
        next_steps=next_steps if next_steps else ["Continue monitoring and improving content quality"]
    )