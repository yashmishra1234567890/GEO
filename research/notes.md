# Product Developer Notes & Decisions

## The Customer
*   **Who:** A local business owner (e.g., a bakery owner, local plumber, boutique agency).
*   **The Problem:** They rank on Google but are invisible on AI search engines. They don't know why, and they don't know SEO jargon.
*   **The Goal:** Show them exactly what is broken and give them the exact code or text to fix it.

## Architectural Tradeoffs
*   **Go Deep, Not Wide:** Explicitly limiting the auditor to 3 core checks. It is better to perfectly diagnose critical RAG failures than to check superficial SEO meta-tags.
*   **The Report IS the Product:** Focused backend architecture specifically on producing the `FixRecommendation` model. If the fix isn't copy-pasteable, the check fails the product requirement.
*   **Scraping over Headless Browsers:** Decided to use standard HTML extraction (BeautifulSoup) over a headless browser (Playwright) for speed and simplicity. If an LLM can't read the static HTML, it is already failing basic GEO.

## Things deliberately NOT building
*   Keyword density tracking
*   Backlink analysis
*   Domain authority scoring
*   Core Web Vitals evaluation
*   Traditional Technical SEO audits
*   **Reason:** These are outside the scope of Generative Engine Optimization. AI visibility relies on information extraction, not traditional ranking signals.