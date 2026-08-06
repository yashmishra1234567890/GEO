"""
Bridge between the pipeline and the LLM.
Pipeline calls functions here. This file handles prompt construction,
API calls, response parsing, and Pydantic validation.

If LLM is unavailable, every function returns a heuristic fallback.
The pipeline NEVER crashes because of LLM failure.
"""

import logging
from typing import List, Optional
from src.models import ExecutiveSummary, CategoryScore, FixRecommendation, PageData
from src.llm.openrouter import OpenRouterClient
from src.llm.prompts import (
    EXECUTIVE_SUMMARY_SYSTEM,
    EXECUTIVE_SUMMARY_PROMPT,
    JARGON_SYSTEM,
    JARGON_PROMPT,
    DESCRIPTION_SYSTEM,
    DESCRIPTION_PROMPT,
)

logger = logging.getLogger(__name__)

# Singleton client (created once, reused everywhere)
_client: Optional[OpenRouterClient] = None

def get_client() -> OpenRouterClient:
    global _client
    if _client is None:
        _client = OpenRouterClient()
    return _client


# ==========================================
# EXECUTIVE SUMMARY
# ==========================================
def generate_executive_summary(
    url: str,
    overall_score: float,
    max_score: float,
    category_scores: List[CategoryScore],
    priority_actions: List[FixRecommendation],
) -> ExecutiveSummary:
    """
    Generates the executive summary using LLM.
    Falls back to heuristic if LLM is unavailable.
    """
    logger.info("[ANALYSIS] Entered generate_executive_summary()")
    
    client = get_client()
    
    logger.info(f"[ANALYSIS] Client created, is_available={client.is_available}")
    logger.info(f"[ANALYSIS] API key in client: {'YES' if client.api_key else 'NO'}")
    
    if client.is_available:
        try:
            cat_breakdown = "\n".join([
                f"  - {cat.name}: {cat.score:.0f}/{cat.weight:.0f}"
                for cat in category_scores
            ])
            
            actions_text = "\n".join([
                f"  {i+1}. {fix.action} (Impact: {fix.impact}, Effort: {fix.effort})"
                for i, fix in enumerate(priority_actions[:5])
            ])
            
            prompt = EXECUTIVE_SUMMARY_PROMPT.format(
                url=url,
                overall_score=f"{overall_score:.0f}",
                max_score=f"{max_score:.0f}",
                category_breakdown=cat_breakdown,
                priority_actions=actions_text or "  No critical fixes identified.",
            )
            
            logger.info(f"[ANALYSIS] Prompt length: {len(prompt)} chars")
            logger.info("[ANALYSIS] Calling client.chat_json()...")
            result = client.chat_json(prompt, system_prompt=EXECUTIVE_SUMMARY_SYSTEM)
            
            if result:
                logger.info("[ANALYSIS] Response received from LLM.")
                logger.info("[ANALYSIS] Returning LLM summary")
                return ExecutiveSummary(**result)
            else:
                logger.error("[ANALYSIS] LLM returned None, using fallback")
                
        except Exception as e:
            logger.exception(f"[ANALYSIS] LLM executive summary failed: {e}")
    
    # Heuristic fallback
    logger.error("[ANALYSIS] Using heuristic fallback for executive summary.")
    return _heuristic_summary(overall_score, max_score, category_scores, priority_actions)


def _heuristic_summary(
    overall_score: float,
    max_score: float,
    category_scores: List[CategoryScore],
    priority_actions: List[FixRecommendation],
) -> ExecutiveSummary:
    """Deterministic fallback when LLM is unavailable."""
    pct = (overall_score / max_score * 100) if max_score > 0 else 0
    
    if pct >= 80:
        message = f"Your website scores {overall_score:.0f}/{max_score:.0f} on AI visibility. You have a strong foundation, but there are still opportunities to improve how AI engines cite your content."
    elif pct >= 60:
        message = f"Your website scores {overall_score:.0f}/{max_score:.0f} on AI visibility. AI engines can partially read your site, but critical gaps are preventing them from confidently recommending your business."
    else:
        message = f"Your website scores {overall_score:.0f}/{max_score:.0f} on AI visibility. Significant structural issues are making your business nearly invisible to AI search engines like ChatGPT and Perplexity."
    
    # Strengths: categories scoring above 70%
    strengths = [
        f"{cat.name} is well-optimized ({cat.score:.0f}/{cat.weight:.0f})"
        for cat in category_scores
        if cat.weight > 0 and (cat.score / cat.weight) >= 0.7
    ] or ["No category scored above 70% yet — but the fixes below will change that quickly."]
    
    # Weaknesses: categories scoring below 50%
    weaknesses = [
        f"{cat.name} needs urgent attention ({cat.score:.0f}/{cat.weight:.0f})"
        for cat in category_scores
        if cat.weight > 0 and (cat.score / cat.weight) < 0.5
    ] or ["All categories show room for improvement."]
    
    # Next steps from priority actions
    next_steps = [fix.action for fix in priority_actions[:3]] or ["Review the detailed findings to identify quick wins."]
    
    return ExecutiveSummary(
        overall_message=message,
        strengths=strengths,
        weaknesses=weaknesses,
        next_steps=next_steps,
    )


# ==========================================
# MARKETING JARGON DETECTION
# ==========================================
def is_marketing_jargon(hero_text: str) -> dict:
    """
    Returns {"is_jargon": bool, "confidence": float, "reason": str}
    Falls back to keyword heuristic.
    """
    client = get_client()
    
    if client.is_available and hero_text:
        try:
            prompt = JARGON_PROMPT.format(hero_text=hero_text[:500])
            result = client.chat_json(prompt, system_prompt=JARGON_SYSTEM, max_tokens=200)
            if result and "is_jargon" in result:
                return result
        except Exception as e:
            logger.error(f"Jargon detection LLM call failed: {e}")
    
    # Heuristic fallback
    buzzwords = ["synergy", "revolutionize", "empower", "innovate", "transform", 
                 "cutting-edge", "next-gen", "paradigm", "excellence", "unleash"]
    text_lower = hero_text.lower()
    buzz_count = sum(1 for bw in buzzwords if bw in text_lower)
    
    return {
        "is_jargon": buzz_count >= 2,
        "confidence": 0.6,
        "reason": f"Found {buzz_count} buzzwords without concrete service descriptions."
    }


# ==========================================
# BUSINESS DESCRIPTION CLARITY
# ==========================================
def is_description_clear(text: str) -> dict:
    """
    Returns {"is_clear": bool, "business_type": str, "missing_elements": list}
    Falls back to phrase-matching heuristic.
    """
    client = get_client()
    
    if client.is_available and text:
        try:
            prompt = DESCRIPTION_PROMPT.format(text=text[:600])
            result = client.chat_json(prompt, system_prompt=DESCRIPTION_SYSTEM, max_tokens=300)
            if result and "is_clear" in result:
                return result
        except Exception as e:
            logger.error(f"Description clarity LLM call failed: {e}")
    
    # Heuristic fallback
    clear_phrases = ["we provide", "we offer", "we build", "we specialize", "we help", "our services"]
    text_lower = text.lower()
    has_clear = any(phrase in text_lower for phrase in clear_phrases)
    
    return {
        "is_clear": has_clear,
        "business_type": "unclear",
        "missing_elements": [] if has_clear else ["Explicit service description (e.g., 'We provide X for Y')"]
    }