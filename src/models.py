from pydantic import BaseModel, Field
from dataclasses import dataclass
from typing import List, Optional, Dict, Any, Literal
from datetime import datetime
import uuid

# ==========================================
# STRICT TYPING & LITERALS
# ==========================================
CategoryType = Literal["AI Readability", "Entity Clarity", "Citeability"]
SeverityType = Literal["Critical", "Warning", "Info", "Passed"]
ImpactType = Literal["High", "Medium", "Low"]
EffortType = Literal["High", "Medium", "Low"]
PriorityType = Literal[1, 2, 3, 4, 5]  # 1 = Do it Monday morning, 5 = Someday

# ==========================================
# 1. NETWORK & EXTRACTION MODELS (Just Facts)
# ==========================================
@dataclass
class FetchResult:
    """Raw result from the network fetcher."""
    url: str
    final_url: Optional[str] = None
    status_code: Optional[int] = None
    html: Optional[str] = None
    headers: Optional[Dict[str, str]] = None
    error: Optional[str] = None
    is_access_blocked: bool = False
    response_time_ms: Optional[float] = None

class ContactInfo(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None

class SchemaMarkup(BaseModel):
    schema_type: str = Field(..., description="e.g., LocalBusiness, Organization, FAQPage")
    raw_data: Dict[str, Any]

class PageData(BaseModel):
    """Neutral representation of a webpage. NO business logic or judgments."""
    url: str
    title: Optional[str] = None
    meta_description: Optional[str] = None
    canonical_url: Optional[str] = None
    language: Optional[str] = None
    
    # Structural facts
    headings: Dict[str, List[str]] = Field(default_factory=dict)
    semantic_elements: List[str] = Field(default_factory=list, description="e.g., ['main', 'article']")
    
    # Content facts
    paragraphs: List[str] = Field(default_factory=list)
    lists: List[List[str]] = Field(default_factory=list)
    tables: List[List[List[str]]] = Field(default_factory=list) # Structured 2D array
    word_count: int = 0
    
    # Entity & Meta facts
    schemas: List[SchemaMarkup] = Field(default_factory=list)
    contact_info: ContactInfo = Field(default_factory=ContactInfo)
    
    # Raw data for LLM/Deep analysis
    raw_text: Optional[str] = None
    
    # Meta / Error Handling
    is_access_blocked: bool = False
    error_message: Optional[str] = None

# ==========================================
# 2. FINDINGS & FIXES (The Evaluation)
# ==========================================
class Evidence(BaseModel):
    page_url: str
    element: str = Field(description="e.g., 'H1', 'meta_description', 'JSON-LD', 'table'")
    found: str 
    expected: str 
    snippet: Optional[str] = None 

class FixRecommendation(BaseModel):
    action: str 
    impact: ImpactType
    effort: EffortType
    priority: PriorityType = Field(description="Calculated from Impact x Effort")
    explanation: str 
    copy_paste_code: Optional[str] = None

class Finding(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    category: CategoryType
    title: str
    severity: SeverityType
    deduction: float = Field(ge=0, description="Points to deduct from category max_score")
    evidence: List[Evidence] = Field(default_factory=list)
    fixes: List[FixRecommendation] = Field(default_factory=list)

# ==========================================
# 3. SCORING & FINAL RESULT (The Product)
# ==========================================
class CategoryScore(BaseModel):
    name: CategoryType
    weight: float = Field(description="Max possible points for this category")
    score: float = Field(description="Final score after deductions")
    findings: List[Finding] = Field(default_factory=list)

class ExecutiveSummary(BaseModel):
    overall_message: str = Field(description="The 'hook' for the business owner")
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    next_steps: List[str] = Field(description="Prioritized actions")

class AuditResult(BaseModel):
    version: str = "1.0.0"
    url: str
    timestamp: datetime = Field(default_factory=datetime.now)
    duration_seconds: float = 0.0
    
    overall_score: float
    max_possible_score: float
    category_scores: List[CategoryScore]
    
    executive_summary: ExecutiveSummary
    pages_analyzed: List[PageData] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)

# ==========================================
# 4. UI / PIPELINE ARTIFACTS (Phase 9 Polish)
# ==========================================
class AuditArtifacts(BaseModel):
    """The complete output of an audit, ready for any UI or CLI. 
    Decouples the pipeline from file I/O."""
    audit_result: AuditResult
    html_content: str
    json_content: str
    html_filename: str
    json_filename: str