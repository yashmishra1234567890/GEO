from typing import List, Optional
from src.checks.base import BaseCheck
from src.models import PageData, Finding, Evidence, FixRecommendation
from src.config.constants import AI_READABILITY as CFG


class AIReadabilityCheck(BaseCheck):
    name = "AI Readability"
    version = "1.1"
    description = "Evaluates if the page structure is easily parsable by LLMs."
    category = "AI Readability"

    # ------------------------------------------------------------------
    # PUBLIC API
    # ------------------------------------------------------------------
    def run(self, pages: List[PageData]) -> List[Finding]:
        findings: List[Finding] = []

        for page in pages:
            if page.is_access_blocked or not page.raw_text:
                continue

            # Run all 7 rules — each returns Optional[Finding]
            rule_checks = [
                self._check_h1,
                self._check_heading_hierarchy,
                self._check_title,
                self._check_meta_description,
                self._check_content_length,
                self._check_semantic_html,
                self._check_paragraph_quality,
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
    # RULE 1: Exactly one H1
    # ------------------------------------------------------------------
    def _check_h1(self, page: PageData) -> Optional[Finding]:
        h1s = page.headings.get("h1", [])

        if len(h1s) == 0:
            return self._create_finding(
                page=page,
                title="Missing H1 Tag",
                severity="Critical",
                deduction=CFG["H1_MISSING_DEDUCTION"],
                element="H1",
                found="No H1 tag found on the page.",
                expected="Exactly one H1 tag summarizing the page content.",
                action="Add a descriptive H1 tag",
                impact="High",
                effort="Low",
                priority=1,
                explanation=(
                    "AI uses the H1 as the primary anchor to understand what "
                    "this page is about. Without it, the page loses context."
                ),
                copy_paste_code="<h1>[Your Core Service] in [Your City/Target Audience]</h1>",
            )

        elif len(h1s) > 1:
            return self._create_finding(
                page=page,
                title="Multiple H1 Tags",
                severity="Warning",
                deduction=CFG["H1_MULTIPLE_DEDUCTION"],
                element="H1",
                found=f"Found {len(h1s)} H1 tags: {', '.join(h1s[:3])}",
                expected="Exactly one H1 tag per page.",
                snippet=f"<h1>{h1s[0]}</h1>\n<h1>{h1s[1]}</h1>",
                action="Consolidate to a single H1",
                impact="Medium",
                effort="Low",
                priority=2,
                explanation=(
                    "Multiple H1s confuse AI about the main topic. Keep the "
                    "most important one as H1, change the rest to H2."
                ),
                copy_paste_code="<!-- Change secondary <h1> tags to <h2> -->",
            )

        return None

    # ------------------------------------------------------------------
    # RULE 2: Heading hierarchy (improved)
    # ------------------------------------------------------------------
    def _check_heading_hierarchy(self, page: PageData) -> Optional[Finding]:
        h1_count = len(page.headings.get("h1", []))
        h2_count = len(page.headings.get("h2", []))
        h3_count = len(page.headings.get("h3", []))

        # Case 1: H3 exists but no H2 (skipped a level)
        if h3_count > 0 and h2_count == 0:
            return self._create_finding(
                page=page,
                title="Broken Heading Hierarchy (Skipped Level)",
                severity="Warning",
                deduction=CFG["HIERARCHY_DEDUCTION"],
                element="Headings",
                found=f"Found {h3_count} H3 tags but zero H2 tags.",
                expected="Headings should follow: H1 → H2 → H3 (no skipping).",
                action="Fix heading hierarchy",
                impact="Medium",
                effort="Low",
                priority=2,
                explanation=(
                    "AI builds a mental outline of the page. Skipping levels "
                    "(H1 → H3) breaks this outline and confuses extraction."
                ),
                copy_paste_code="<!-- Add H2 headings before your H3 sections -->",
            )

        # Case 2: H2 exists but no H1 (structure starts mid-way)
        if h2_count > 0 and h1_count == 0:
            return self._create_finding(
                page=page,
                title="Headings Start Without H1",
                severity="Warning",
                deduction=CFG["HIERARCHY_DEDUCTION"],
                element="Headings",
                found=f"Found {h2_count} H2 tags but no H1 tag.",
                expected="Every page should start with a single H1, then H2s.",
                action="Add an H1 before your H2 headings",
                impact="Medium",
                effort="Low",
                priority=2,
                explanation=(
                    "AI expects the page to begin with an H1. Without it, "
                    "the H2s lack a parent context."
                ),
                copy_paste_code="<h1>[Page Topic]</h1>\n<!-- Then your existing H2s -->",
            )

        # Case 3: Only H3s, no H1 or H2 (completely flat)
        if h3_count > 0 and h2_count == 0 and h1_count == 0:
            return self._create_finding(
                page=page,
                title="No Heading Structure",
                severity="Critical",
                deduction=CFG["HIERARCHY_DEDUCTION"],
                element="Headings",
                found=f"Only H3 tags found ({h3_count}). No H1 or H2.",
                expected="Logical structure: H1 → H2 → H3.",
                action="Rebuild heading structure",
                impact="High",
                effort="Medium",
                priority=1,
                explanation=(
                    "The page has no heading structure. AI cannot build "
                    "any meaningful outline from this."
                ),
                copy_paste_code=(
                    "<h1>[Main Topic]</h1>\n"
                    "<h2>[Subtopic]</h2>\n"
                    "<h3>[Detail]</h3>"
                ),
            )

        return None

    # ------------------------------------------------------------------
    # RULE 3: Meaningful title
    # ------------------------------------------------------------------
    def _check_title(self, page: PageData) -> Optional[Finding]:
        title = (page.title or "").strip()
        h1 = page.headings.get("h1", [""])[0] if page.headings.get("h1") else ""

        # Check for generic titles
        is_generic = title.lower() in CFG["BAD_TITLES"]
        is_too_short = len(title) < CFG["MIN_TITLE_LENGTH"]
        # Title same as H1 with no extra context is weak
        is_duplicate_h1 = (title.lower() == h1.lower()) and len(title) < 20

        if is_generic or is_too_short or is_duplicate_h1:
            return self._create_finding(
                page=page,
                title="Weak or Generic Page Title",
                severity="Warning",
                deduction=CFG["TITLE_DEDUCTION"],
                element="Title",
                found=f"Title: '{title}'",
                expected="A descriptive title (10-60 chars) that clearly states the page's value.",
                snippet="<title>...</title>",
                action="Rewrite page title",
                impact="Medium",
                effort="Low",
                priority=2,
                explanation=(
                    "The title is the first thing AI reads. Generic titles "
                    "like 'Home' or titles identical to H1 give zero context."
                ),
                copy_paste_code="<title>[Primary Keyword] — [Business Name]</title>",
            )

        return None

    # ------------------------------------------------------------------
    # RULE 4: Meta description
    # ------------------------------------------------------------------
    def _check_meta_description(self, page: PageData) -> Optional[Finding]:
        meta = (page.meta_description or "").strip()

        if not meta or len(meta) < CFG["MIN_META_LENGTH"]:
            return self._create_finding(
                page=page,
                title="Missing or Weak Meta Description",
                severity="Warning",
                deduction=CFG["META_DEDUCTION"],
                element="Meta Description",
                found=(
                    f"Meta description too short: '{meta}'"
                    if meta
                    else "No meta description found."
                ),
                expected="A concise summary (120-160 chars) of the page.",
                snippet='<meta name="description" content="...">',
                action="Add a Meta Description",
                impact="Medium",
                effort="Low",
                priority=2,
                explanation=(
                    "AI engines often use the meta description as a quick "
                    "summary to decide whether the page is relevant."
                ),
                copy_paste_code=(
                    '<meta name="description" content="[Business Name] provides '
                    '[Core Service] for [Target Audience] in [Location].">'
                ),
            )

        return None

    # ------------------------------------------------------------------
    # RULE 5: Enough readable content
    # ------------------------------------------------------------------
    def _check_content_length(self, page: PageData) -> Optional[Finding]:
        if page.word_count < CFG["MIN_WORD_COUNT"]:
            return self._create_finding(
                page=page,
                title="Low Content Volume",
                severity="Warning",
                deduction=CFG["CONTENT_LENGTH_DEDUCTION"],
                element="Content",
                found=f"Only {page.word_count} words found on the page.",
                expected=f"At least {CFG['MIN_WORD_COUNT']} words of substantive content.",
                action="Expand page content",
                impact="High",
                effort="Medium",
                priority=3,
                explanation=(
                    "AI needs enough text to understand the context. "
                    "Thin pages are often ignored in retrieval."
                ),
                copy_paste_code="<!-- Add a paragraph explaining your service in detail -->",
            )

        return None

    # ------------------------------------------------------------------
    # RULE 6: Semantic HTML
    # ------------------------------------------------------------------
    def _check_semantic_html(self, page: PageData) -> Optional[Finding]:
        # page.semantic_elements contains tags like ['main', 'article', 'section']
        core_semantics = {"main", "article"}
        found_semantics = set(page.semantic_elements)

        if not found_semantics.intersection(core_semantics):
            return self._create_finding(
                page=page,
                title="Missing Semantic HTML Wrappers",
                severity="Info",
                deduction=CFG["SEMANTIC_DEDUCTION"],
                element="HTML Structure",
                found="No <main> or <article> tags found.",
                expected="Core content wrapped in <main> or <article>.",
                action="Add semantic HTML wrapper",
                impact="Low",
                effort="Low",
                priority=4,
                explanation=(
                    "Semantic tags help AI distinguish main content from "
                    "navigation, footers, and sidebars."
                ),
                copy_paste_code="<main>\n  <!-- Your core content here -->\n</main>",
            )

        return None

    # ------------------------------------------------------------------
    # RULE 7: Paragraph quality (average-based, not just extremes)
    # ------------------------------------------------------------------
    def _check_paragraph_quality(self, page: PageData) -> Optional[Finding]:
        paragraphs = page.paragraphs

        if not paragraphs:
            return None

        tiny_threshold = CFG["TINY_PARAGRAPH_CHARS"]
        huge_threshold = CFG["HUGE_PARAGRAPH_CHARS"]
        tiny_ratio = CFG["TINY_PARAGRAPH_RATIO"]

        tiny_paras = [p for p in paragraphs if len(p) < tiny_threshold]
        huge_paras = [p for p in paragraphs if len(p) > huge_threshold]
        avg_length = sum(len(p) for p in paragraphs) / len(paragraphs)

        # Case 1: Too many tiny paragraphs (fragmented)
        if len(tiny_paras) > len(paragraphs) * tiny_ratio:
            return self._create_finding(
                page=page,
                title="Poor Paragraph Structure (Too Fragmented)",
                severity="Info",
                deduction=CFG["PARAGRAPH_QUALITY_DEDUCTION"],
                element="Paragraphs",
                found=(
                    f"{len(tiny_paras)} out of {len(paragraphs)} paragraphs "
                    f"are under {tiny_threshold} chars. Avg length: {avg_length:.0f} chars."
                ),
                expected="Paragraphs should convey a complete thought (40-300 chars).",
                action="Consolidate short paragraphs",
                impact="Low",
                effort="Low",
                priority=4,
                explanation=(
                    "Fragmented text makes it hard for AI to extract "
                    "coherent answers. Combine related sentences."
                ),
                copy_paste_code="<!-- Combine short sentences into full paragraphs -->",
            )

        # Case 2: Wall of text (huge paragraphs)
        elif huge_paras:
            return self._create_finding(
                page=page,
                title="Poor Paragraph Structure (Wall of Text)",
                severity="Info",
                deduction=CFG["PARAGRAPH_QUALITY_DEDUCTION"],
                element="Paragraphs",
                found=(
                    f"Found {len(huge_paras)} paragraphs over {huge_threshold} chars. "
                    f"Avg length: {avg_length:.0f} chars."
                ),
                expected="Break up large blocks into 100-300 char paragraphs.",
                action="Break up long paragraphs",
                impact="Low",
                effort="Low",
                priority=4,
                explanation=(
                    "Walls of text are hard for AI to chunk and cite. "
                    "Split them into smaller, focused paragraphs."
                ),
                copy_paste_code="<!-- Split long paragraphs into smaller ones -->",
            )

        return None