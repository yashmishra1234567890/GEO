import re
from typing import List, Optional
from src.checks.base import BaseCheck
from src.models import PageData, Finding, Evidence, FixRecommendation
from src.config.constants import CITEABILITY as CFG


class CiteabilityCheck(BaseCheck):
    name = "Citeability"
    version = "1.0"
    description = "Evaluates if content is structured for easy AI citation and extraction."
    category = "Citeability"

    # ------------------------------------------------------------------
    # PUBLIC API
    # ------------------------------------------------------------------
    def run(self, pages: List[PageData]) -> List[Finding]:
        findings: List[Finding] = []

        for page in pages:
            if page.is_access_blocked or not page.raw_text:
                continue

            # Run all checks — each returns Optional[Finding]
            rule_checks = [
                self._check_lists,
                self._check_tables,
                self._check_faq_section,
                self._check_facts_density,
                self._check_definitions,
                self._check_content_chunks,
            ]

            for check_fn in rule_checks:
                finding = check_fn(page)
                if finding is not None:
                    findings.append(finding)

        return findings

    # ------------------------------------------------------------------
    # HELPER: Single factory for all Findings
    # ------------------------------------------------------------------
    def _create_finding(
        self,
        page: PageData,
        title: str,
        severity: str,
        deduction: float,
        element: str,
        found: str,
        expected: str,
        snippet: str = "",
        action: str = "",
        impact: str = "Medium",
        effort: str = "Low",
        priority: int = 2,
        explanation: str = "",
        copy_paste_code: str = "",
    ) -> Finding:
        return Finding(
            category=self.category,
            title=title,
            severity=severity,
            deduction=deduction,
            evidence=[
                Evidence(
                    page_url=page.url,
                    element=element,
                    found=found,
                    expected=expected,
                    snippet=snippet,
                )
            ],
            fixes=[
                FixRecommendation(
                    action=action,
                    impact=impact,
                    effort=effort,
                    priority=priority,
                    explanation=explanation,
                    copy_paste_code=copy_paste_code,
                )
            ]
            if action
            else [],
        )

    # ------------------------------------------------------------------
    # RULE 1: Lists present (easy extraction)
    # ------------------------------------------------------------------
    def _check_lists(self, page: PageData) -> Optional[Finding]:
        if len(page.lists) < CFG["MIN_LISTS"]:
            return self._create_finding(
                page=page,
                title="No Structured Lists Found",
                severity="Warning",
                deduction=CFG["LIST_DEDUCTION"],
                element="Lists",
                found=f"Only {len(page.lists)} lists detected on the page.",
                expected=f"At least {CFG['MIN_LISTS']} bulleted or numbered list.",
                action="Add bulleted or numbered lists",
                impact="Medium",
                effort="Low",
                priority=2,
                explanation=(
                    "Lists are easily extracted by AI engines. They signal clear, "
                    "structured information that can be cited directly."
                ),
                copy_paste_code=(
                    "<ul>\n"
                    "  <li>[Key point 1]</li>\n"
                    "  <li>[Key point 2]</li>\n"
                    "  <li>[Key point 3]</li>\n"
                    "</ul>"
                ),
            )
        
        return None

    # ------------------------------------------------------------------
    # RULE 2: Tables present (structured data)
    # ------------------------------------------------------------------
    def _check_tables(self, page: PageData) -> Optional[Finding]:
        if len(page.tables) < CFG["MIN_TABLES"]:
            return self._create_finding(
                page=page,
                title="No Data Tables Found",
                severity="Warning",
                deduction=CFG["TABLE_DEDUCTION"],
                element="Tables",
                found=f"No structured tables detected on the page.",
                expected="At least one table with comparison or specification data.",
                action="Add a data table for comparisons or specifications",
                impact="Medium",
                effort="Medium",
                priority=2,
                explanation=(
                    "Tables are gold for AI extraction. They provide structured "
                    "relationships between data points."
                ),
                copy_paste_code=(
                    "<table>\n"
                    "  <thead>\n"
                    "    <tr><th>Feature</th><th>Option A</th><th>Option B</th></tr>\n"
                    "  </thead>\n"
                    "  <tbody>\n"
                    "    <tr><td>Price</td><td>$X</td><td>$Y</td></tr>\n"
                    "  </tbody>\n"
                    "</table>"
                ),
            )
        
        return None

    # ------------------------------------------------------------------
    # RULE 3: FAQ section
    # ------------------------------------------------------------------
    def _check_faq_section(self, page: PageData) -> Optional[Finding]:
        raw_text = (page.raw_text or "").lower()
        has_faq = any(keyword in raw_text for keyword in CFG["FAQ_KEYWORDS"])
        
        # Also check for question patterns
        question_count = len(re.findall(r'\b\w+\?\b', raw_text))
        
        if not has_faq and question_count < 3:
            return self._create_finding(
                page=page,
                title="Missing FAQ or Q&A Section",
                severity="Warning",
                deduction=CFG["FAQ_DEDUCTION"],
                element="FAQ",
                found="No FAQ section detected and few questions in content.",
                expected="Dedicated FAQ section or multiple Q&A pairs.",
                action="Add an FAQ section with common questions",
                impact="High",
                effort="Medium",
                priority=2,
                explanation=(
                    "AI engines love FAQ sections. They directly map to user queries "
                    "and provide clean question-answer pairs for citation."
                ),
                copy_paste_code=(
                    "<section id='faq'>\n"
                    "  <h2>Frequently Asked Questions</h2>\n"
                    "  <div class='question'>\n"
                    "    <h3>What is [service]?</h3>\n"
                    "    <p>[Clear answer]</p>\n"
                    "  </div>\n"
                    "</section>"
                ),
            )
        
        return None

    # ------------------------------------------------------------------
    # RULE 4: Facts density (numbers, stats, data)
    # ------------------------------------------------------------------
    def _check_facts_density(self, page: PageData) -> Optional[Finding]:
        raw_text = page.raw_text or ""
        fact_count = 0
        
        for pattern in CFG["FACT_PATTERNS"]:
            matches = re.findall(pattern, raw_text)
            fact_count += len(matches)
        
        if fact_count < CFG["MIN_FACT_COUNT"]:
            return self._create_finding(
                page=page,
                title="Low Fact Density",
                severity="Info",
                deduction=CFG["FACT_DEDUCTION"],
                element="Content",
                found=f"Only {fact_count} factual data points detected (percentages, years, quantities).",
                expected=f"At least {CFG['MIN_FACT_COUNT']} concrete facts or statistics.",
                action="Add more specific data, statistics, and quantifiable claims",
                impact="Medium",
                effort="Medium",
                priority=3,
                explanation=(
                    "AI prefers content with verifiable facts. Numbers, percentages, "
                    "and specific data make content more citable and trustworthy."
                ),
                copy_paste_code=(
                    "<p>Our service has helped <strong>500+ customers</strong> achieve "
                    "<strong>30% better results</strong> in just <strong>90 days</strong>.</p>"
                ),
            )
        
        return None

    # ------------------------------------------------------------------
    # RULE 5: Definitions present
    # ------------------------------------------------------------------
    def _check_definitions(self, page: PageData) -> Optional[Finding]:
        raw_text = page.raw_text or ""
        has_definition = False
        
        for pattern in CFG["DEFINITION_PATTERNS"]:
            if re.search(pattern, raw_text, re.IGNORECASE):
                has_definition = True
                break
        
        if not has_definition:
            return self._create_finding(
                page=page,
                title="No Clear Definitions Found",
                severity="Info",
                deduction=CFG["DEFINITION_DEDUCTION"],
                element="Content",
                found="No definition patterns detected (e.g., 'X is a Y').",
                expected="Clear definitions of key terms or concepts.",
                action="Add definitions for industry terms or services",
                impact="Low",
                effort="Low",
                priority=4,
                explanation=(
                    "Definitions help AI understand terminology and provide accurate "
                    "answers to 'what is' questions."
                ),
                copy_paste_code=(
                    "<h3>What is [Term]?</h3>\n"
                    "<p>[Term] is a [type] that provides [benefit] for [audience].</p>"
                ),
            )
        
        return None

    # ------------------------------------------------------------------
    # RULE 6: Content chunking (readable segments)
    # ------------------------------------------------------------------
    def _check_content_chunks(self, page: PageData) -> Optional[Finding]:
        paragraphs = page.paragraphs
        
        if not paragraphs:
            return None
        
        # Check for very long paragraphs (hard to extract from)
        huge_threshold = 800  # chars
        huge_paras = [p for p in paragraphs if len(p) > huge_threshold]
        
        if len(huge_paras) > len(paragraphs) * 0.3:  # >30% are too long
            return self._create_finding(
                page=page,
                title="Content Not Well-Chunked",
                severity="Info",
                deduction=CFG["CHUNK_DEDUCTION"],
                element="Paragraphs",
                found=f"{len(huge_paras)} out of {len(paragraphs)} paragraphs exceed 800 characters.",
                expected="Short, focused paragraphs (under 800 chars each).",
                action="Break long paragraphs into shorter, focused chunks",
                impact="Low",
                effort="Low",
                priority=4,
                explanation=(
                    "AI extracts better from short, focused paragraphs. Long walls "
                    "of text make it harder to identify key information."
                ),
                copy_paste_code="<!-- Break paragraphs every 2-4 sentences -->",
            )
        
        return None