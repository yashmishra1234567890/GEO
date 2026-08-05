from time import time
from typing import List
from src.models import PageData, Finding, CategoryScore, AuditResult
from src.checks.base import BaseCheck
from src.scoring.engine import CATEGORY_WEIGHTS, calculate_category_score, calculate_overall_score

# Placeholder imports for Phase 3
# from src.fetcher import fetch_pages
# from src.extractor import extract_pages
# from src.checks.ai_readability import AIReadabilityCheck
# from src.checks.entity_clarity import EntityClarityCheck
# from src.checks.citeability import CiteabilityCheck

def run_audit(url: str) -> AuditResult:
    """
    Main orchestrator for the GEO Audit.
    """
    # 1. Fetch & Extract (Phase 3)
    # raw_html_pages = fetch_pages(url)
    # pages: List[PageData] = extract_pages(raw_html_pages)
    pages: List[PageData] = [] 
    
    # 2. Initialize Checks (Phase 3)
    # checks: List[BaseCheck] = [
    #     AIReadabilityCheck(), 
    #     EntityClarityCheck(), 
    #     CiteabilityCheck()
    # ]
    checks: List[BaseCheck] = []
    
    # 3. Run Checks & Group Findings by Category
    all_findings: List[Finding] = []
    for check in checks:
        findings = check.run(pages)
        all_findings.extend(findings)
        
    # 4. Calculate Scores
    category_scores: List[CategoryScore] = []
    for category_name, max_score in CATEGORY_WEIGHTS.items():
        cat_findings = [f for f in all_findings if f.category == category_name]
        final_score = calculate_category_score(cat_findings, max_score)
        
        category_scores.append(
            CategoryScore(
                name=category_name,
                score=final_score,
                max_score=max_score,
                findings=cat_findings
            )
        )
        
    overall_score, max_possible_score = calculate_overall_score(category_scores)
    
    # 5. Generate Summary (Phase 4 - LLM Integration)
    summary = "Executive summary will be generated here based on the findings."
    
    return AuditResult(
        url=url,
        overall_score=overall_score,
        max_possible_score=max_possible_score,
        category_scores=category_scores,
        executive_summary=summary,
        pages_analyzed=pages
    )


from src.llm.openrouter import OpenRouterClient # Assume this exists

def get_llm_client(use_llm: bool):
    if not use_llm: return None
    try:
        return OpenRouterClient()
    except Exception:
        return None

def run_audit(url: str, use_llm: bool = True) -> AuditResult:
    start_time = time.time()
    pages, errors = _fetch_and_extract(url)
    
    if not pages:
        return _build_error_result(url, errors, time.time() - start_time)

    findings = _run_checks(pages, use_llm)
    cat_scores, overall, max_score, priority_actions = _calculate_scores(findings)
    summary = _generate_summary(overall, max_score, cat_scores, priority_actions, use_llm)
    
    return _build_result(url, overall, max_score, cat_scores, summary, pages, errors, time.time() - start_time)

# ... helper functions (_fetch_and_extract, _run_checks, etc.) implemented below ...