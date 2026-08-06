import re
from typing import List, Optional
from src.checks.base import BaseCheck
from src.models import PageData, Finding, Evidence, FixRecommendation
from src.config.constants import ENTITY_CLARITY as CFG


class EntityClarityCheck(BaseCheck):
    name = "Entity Clarity"
    version = "1.0"
    description = "Evaluates if the page clearly communicates business entity information."
    category = "Entity Clarity"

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
                self._check_business_name,
                self._check_contact_info,
                self._check_about_content,
                self._check_schema_markup,
                self._check_location_info,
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
    # RULE 1: Business name clarity
    # ------------------------------------------------------------------
    def _check_business_name(self, page: PageData) -> Optional[Finding]:
        title = (page.title or "").lower()
        h1s = page.headings.get("h1", [])
        
        # Check if business name appears in title or H1
        has_business_indicator = any(
            word in title for word in ["llc", "inc", "corp", "company", "services", "group"]
        )
        
        if not has_business_indicator and len(h1s) == 0:
            return self._create_finding(
                page=page,
                title="Missing Clear Business Identity",
                severity="Warning",
                deduction=CFG["BUSINESS_NAME_DEDUCTION"],
                element="Title/H1",
                found="No clear business name or type indicator found.",
                expected="Business name or type should appear in title or main heading.",
                action="Add business name to page title or H1",
                impact="High",
                effort="Low",
                priority=2,
                explanation=(
                    "AI needs to understand what business this page represents. "
                    "Without a clear business name, entity association is weak."
                ),
                copy_paste_code="<title>[Business Name] - [Core Service]</title>",
            )
        
        return None

    # ------------------------------------------------------------------
    # RULE 2: Contact information completeness
    # ------------------------------------------------------------------
    def _check_contact_info(self, page: PageData) -> Optional[Finding]:
        contact = page.contact_info
        missing = []
        
        if not contact.name:
            missing.append("business name")
        if not contact.phone:
            missing.append("phone number")
        if not contact.email:
            missing.append("email address")
        if not contact.address:
            missing.append("physical address")
        
        if len(missing) >= 2:
            return self._create_finding(
                page=page,
                title="Incomplete Contact Information",
                severity="Critical",
                deduction=CFG["CONTACT_INFO_DEDUCTION"],
                element="Contact Info",
                found=f"Missing: {', '.join(missing)}",
                expected="Complete NAP (Name, Address, Phone) plus email.",
                action="Add complete contact information",
                impact="High",
                effort="Low",
                priority=1,
                explanation=(
                    "Local businesses must have complete NAP data for AI to trust "
                    "and cite them. Missing contact info signals low credibility."
                ),
                copy_paste_code=(
                    "<div class='contact-info'>\n"
                    "  <p><strong>Business Name:</strong> [Your Business]</p>\n"
                    "  <p><strong>Address:</strong> [123 Main St, City, State ZIP]</p>\n"
                    "  <p><strong>Phone:</strong> [(555) 123-4567]</p>\n"
                    "  <p><strong>Email:</strong> [info@yourbusiness.com]</p>\n"
                    "</div>"
                ),
            )
        
        return None

    # ------------------------------------------------------------------
    # RULE 3: About/content clarity
    # ------------------------------------------------------------------
    def _check_about_content(self, page: PageData) -> Optional[Finding]:
        raw_text = (page.raw_text or "").lower()
        
        about_indicators = ["about", "who we are", "our story", "about us"]
        has_about = any(indicator in raw_text for indicator in about_indicators)
        
        # Check for service descriptions
        service_words = ["service", "offer", "provide", "specialize", "expert"]
        has_service_desc = any(word in raw_text for word in service_words)
        
        if not has_about and not has_service_desc:
            return self._create_finding(
                page=page,
                title="Missing Business Context",
                severity="Warning",
                deduction=CFG["ABOUT_CONTENT_DEDUCTION"],
                element="Page Content",
                found="No 'About' section or service description detected.",
                expected="Clear description of who you are and what you offer.",
                action="Add about section or service description",
                impact="Medium",
                effort="Medium",
                priority=2,
                explanation=(
                    "AI needs context about the business to answer queries. "
                    "Pages without clear 'who/what' information are less useful."
                ),
                copy_paste_code=(
                    "<section id='about'>\n"
                    "  <h2>About [Business Name]</h2>\n"
                    "  <p>We provide [core service] to [target audience] in [location]. "
                    "With [X] years of experience...</p>\n"
                    "</section>"
                ),
            )
        
        return None

    # ------------------------------------------------------------------
    # RULE 4: Schema markup presence
    # ------------------------------------------------------------------
    def _check_schema_markup(self, page: PageData) -> Optional[Finding]:
        if not page.schemas:
            return self._create_finding(
                page=page,
                title="Missing Structured Data (Schema.org)",
                severity="Warning",
                deduction=CFG["SCHEMA_DEDUCTION"],
                element="Schema Markup",
                found="No JSON-LD schema markup detected on the page.",
                expected="LocalBusiness or Organization schema with NAP data.",
                action="Add LocalBusiness schema markup",
                impact="High",
                effort="Medium",
                priority=2,
                explanation=(
                    "Schema markup helps AI engines extract structured facts about "
                    "your business. Without it, AI must parse unstructured HTML."
                ),
                copy_paste_code=(
                    '<script type="application/ld+json">\n'
                    '{\n'
                    '  "@context": "https://schema.org",\n'
                    '  "@type": "LocalBusiness",\n'
                    '  "name": "[Business Name]",\n'
                    '  "address": {\n'
                    '    "@type": "PostalAddress",\n'
                    '    "streetAddress": "123 Main St",\n'
                    '    "addressLocality": "City",\n'
                    '    "addressRegion": "State",\n'
                    '    "postalCode": "12345"\n'
                    '  },\n'
                    '  "telephone": "(555) 123-4567"\n'
                    '}\n'
                    '</script>'
                ),
            )
        
        return None

    # ------------------------------------------------------------------
    # RULE 5: Location information for local businesses
    # ------------------------------------------------------------------
    def _check_location_info(self, page: PageData) -> Optional[Finding]:
        raw_text = (page.raw_text or "").lower()
        
        # Check for location indicators
        location_patterns = [
            r'\b\d{5}\b',  # ZIP codes
            r'\b[a-z]+\s*,\s*[a-z]+\s+\d{5}\b',  # City, State ZIP
            r'\bserving\s+[a-z]+\b',  # "Serving [area]"
            r'\blocated\s+in\s+[a-z]+\b',  # "Located in [place]"
        ]
        
        has_location = any(re.search(pattern, raw_text) for pattern in location_patterns)
        
        if not has_location:
            return self._create_finding(
                page=page,
                title="Missing Geographic Context",
                severity="Info",
                deduction=CFG["LOCATION_DEDUCTION"],
                element="Page Content",
                found="No geographic/location references detected.",
                expected="Mention service areas, city, or region.",
                action="Add location/service area information",
                impact="Medium",
                effort="Low",
                priority=3,
                explanation=(
                    "For local businesses, AI needs to know your service area to "
                    "answer location-based queries like '[service] near me'."
                ),
                copy_paste_code=(
                    "<p>Proudly serving [City], [Neighborhood], and surrounding areas.</p>"
                ),
            )
        
        return None