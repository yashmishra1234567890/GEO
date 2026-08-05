import os
from jinja2 import Environment, FileSystemLoader
from src.models import AuditResult

def generate_html_report(audit_result: AuditResult, output_dir: str = "output/reports") -> str:
    """Renders the AuditResult into a standalone HTML file."""
    
    # Setup Jinja2
    template_dir = os.path.join(os.path.dirname(__file__), "templates")
    env = Environment(loader=FileSystemLoader(template_dir))
    template = env.get_template("report.html.jinja")
    
    # Calculate percentages for UI progress bars
    category_data = []
    for cat in audit_result.category_scores:
        pct = (cat.score / cat.weight * 100) if cat.weight > 0 else 0
        category_data.append({
            "name": cat.name,
            "score": round(cat.score, 1),
            "weight": cat.weight,
            "percentage": round(pct),
            "findings": cat.findings
        })

    # Render HTML
    html_content = template.render(
        url=audit_result.url,
        timestamp=audit_result.timestamp.strftime("%B %d, %Y at %H:%M"),
        overall_score=round(audit_result.overall_score, 1),
        max_score=audit_result.max_possible_score,
        overall_pct=round((audit_result.overall_score / audit_result.max_possible_score) * 100),
        summary=audit_result.executive_summary,
        categories=category_data,
        duration=round(audit_result.duration_seconds, 2)
    )
    
    # Save to file
    os.makedirs(output_dir, exist_ok=True)
    safe_url = audit_result.url.replace("https://", "").replace("http://", "").replace("/", "_")
    filename = f"GEO_Audit_{safe_url}_{audit_result.timestamp.strftime('%Y%m%d_%H%M')}.html"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    return filepath

import os
from jinja2 import Environment, FileSystemLoader
from src.models import AuditResult

def calculate_grade(score: float, max_score: float) -> str:
    pct = (score / max_score * 100) if max_score > 0 else 0
    if pct >= 95: return "A+"
    if pct >= 90: return "A"
    if pct >= 80: return "B"
    if pct >= 70: return "C"
    if pct >= 60: return "D"
    return "F"

def get_progress_color(pct: float) -> str:
    if pct >= 80: return "var(--success)"
    if pct >= 60: return "var(--warning)"
    return "var(--danger)"

def prepare_context(audit: AuditResult) -> dict:
    categories = []
    for cat in audit.category_scores:
        pct = (cat.score / cat.weight * 100) if cat.weight > 0 else 0
        categories.append({
            "name": cat.name,
            "score": round(cat.score, 1),
            "weight": cat.weight,
            "percentage": round(pct),
            "color": get_progress_color(pct),
            "findings": cat.findings
        })

    overall_pct = (audit.overall_score / audit.max_possible_score * 100) if audit.max_possible_score > 0 else 0
    
    return {
        "url": audit.url,
        "timestamp": audit.timestamp.strftime("%B %d, %Y at %H:%M"),
        "duration": round(audit.duration_seconds, 2),
        "overall_score": round(audit.overall_score, 1),
        "max_score": audit.max_possible_score,
        "overall_pct": round(overall_pct),
        "grade": calculate_grade(audit.overall_score, audit.max_possible_score),
        "grade_color": get_progress_color(overall_pct),
        "summary": audit.executive_summary,
        "categories": categories,
        "version": audit.version,
        "pages_analyzed": len(audit.pages_analyzed),
        "errors": audit.errors
    }

def generate_html_report(audit: AuditResult, output_dir: str = "output/reports") -> str:
    template_dir = os.path.join(os.path.dirname(__file__), "templates")
    env = Environment(loader=FileSystemLoader(template_dir))
    template = env.get_template("report.html.jinja")
    
    context = prepare_context(audit)
    html_content = template.render(**context)
    
    os.makedirs(output_dir, exist_ok=True)
    safe_url = audit.url.replace("https://", "").replace("http://", "").replace("/", "_").strip("_")
    filename = f"GEO_Audit_{safe_url}_{audit.timestamp.strftime('%Y%m%d_%H%M')}.html"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    return filepath