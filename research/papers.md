# Academic & Industry Context

## GEO: Generative Engine Optimization (Princeton/IIT - 2023)
*   **Key Idea:** Adding statistics, structuring data clearly, and using authoritative language significantly boosts visibility in generative AI responses compared to traditional keyword stuffing.
*   **Why it matters:** Proves that structural formatting directly influences LLM retrieval algorithms.
*   **Why this influenced our product:** It forms the foundation for the "Citeability" check, validating the need to explicitly look for tables, lists, and hard facts rather than just evaluating paragraph text.

## Retrieval-Augmented Generation for Large Language Models: A Survey
*   **Key Idea:** Standard chunking strategies depend heavily on natural paragraph breaks and heading tags. Broken HTML directly correlates to bad vector embeddings.
*   **Why it matters:** Establishes the baseline requirement for semantic HTML.
*   **Why this influenced our product:** Drives the logic behind the "AI Readability" check. If heading tags are skipped or broken, the text chunking fails.