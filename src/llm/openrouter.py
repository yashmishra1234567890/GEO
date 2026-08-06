import requests
import logging
import os
from dotenv import load_dotenv
from typing import Optional, Dict, Any

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)


class OpenRouterClient:
    """
    The ONLY file in the entire repo that talks to the internet for LLM.
    If you want to switch providers, change ONLY this file.
    """
    
    BASE_URL = "https://openrouter.ai/api/v1/chat/completions"
    
    def __init__(self, api_key: Optional[str] = None, default_model: str = "nvidia/nemotron-3-ultra-550b-a55b:free"):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        self.default_model = default_model
        
        if not self.api_key:
            logger.warning("[LLM] OPENROUTER_API_KEY not set. LLM features will use heuristic fallback.")
            logger.warning("[LLM] Get your API key from https://openrouter.ai/keys")
        else:
            logger.info("[LLM] API key loaded: YES")
            logger.info(f"[LLM] API key prefix: {self.api_key[:15]}...")
    
    @property
    def is_available(self) -> bool:
        return bool(self.api_key)
    
    def chat(
        self,
        prompt: str,
        system_prompt: str = "You are a helpful assistant. Respond only in valid JSON.",
        model: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 1000,
        timeout: int = 30,
        retries: int = 3,
    ) -> Optional[str]:
        """
        Sends a prompt to OpenRouter and returns the raw text response.
        Returns None if anything fails (never raises exceptions).
        """
        if not self.is_available:
            logger.error("[LLM] API key not available, skipping request.")
            return None
        
        logger.info("[LLM] Starting analysis...")
        logger.info(f"[LLM] API key detected: {self.api_key[:10]}..." if self.api_key else "[LLM] No API key")
        logger.info(f"[LLM] Using model: {model or self.default_model}")
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            # Optional but recommended by OpenRouter
            "HTTP-Referer": "https://github.com/yourusername/geo-auditor",
            "X-Title": "GEO Auditor",
        }
        
        payload = {
            "model": model or self.default_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "reasoning": {"enabled": True},
        }
        
        logger.info("[LLM] Creating request...")
        logger.info(f"[LLM] Request payload size: {len(str(payload))} bytes")
        logger.debug(f"[LLM] Final request payload: {payload}")
        
        for attempt in range(retries):
            try:
                logger.info(f"[OPENROUTER] Sending HTTP request (attempt {attempt + 1}/{retries})...")
                logger.info(f"[OPENROUTER] POST {self.BASE_URL}")
                response = requests.post(
                    self.BASE_URL,
                    headers=headers,
                    json=payload,
                    timeout=timeout,
                )
                
                # Log complete HTTP response
                logger.info(f"[OPENROUTER] HTTP Status: {response.status_code}")
                logger.info(f"[OPENROUTER] Response headers: {dict(response.headers)}")
                logger.info(f"[OPENROUTER] Response body: {response.text}")
                
                response.raise_for_status()
                
                data = response.json()
                logger.info(f"[LLM] Raw JSON:\n{__import__('json').dumps(data, indent=2)}")
                
                # Safer content extraction
                choices = data.get("choices", [])
                if not choices:
                    logger.error("[LLM] No choices in response")
                    return None
                    
                message = choices[0].get("message", {})
                if not message:
                    logger.error("[LLM] No message in choice")
                    return None
                    
                content = message.get("content", "")
                logger.info(f"[LLM] Assistant Content:\n{content}")
                
                if "reasoning" in message:
                    logger.info(f"[LLM] Reasoning:\n{message['reasoning']}")
                
                if "reasoning_details" in message:
                    logger.info("[LLM] reasoning_details received.")
                
                logger.info("[OPENROUTER] Response received")
                logger.info(f"[OPENROUTER] Response content length: {len(content)} chars")
                return content.strip()
                
            except requests.exceptions.Timeout:
                logger.error(f"[LLM] OpenRouter request timed out on attempt {attempt + 1}.")
                if attempt == retries - 1:
                    logger.exception("[LLM] All retries exhausted due to timeout")
                    return None
            except requests.exceptions.HTTPError as e:
                logger.error(f"[LLM] OpenRouter HTTP error: {e.response.status_code} - {e.response.text}")
                if attempt == retries - 1:
                    logger.exception(f"[LLM] All retries exhausted due to HTTP error {e.response.status_code}")
                    return None
            except requests.exceptions.RequestException as e:
                logger.error(f"[LLM] OpenRouter request failed: {e}")
                if attempt == retries - 1:
                    logger.exception("[LLM] All retries exhausted due to request exception")
                    return None
            except (KeyError, IndexError) as e:
                logger.exception(f"[LLM] Unexpected OpenRouter response structure: {e}")
                return None
        
        return None
    
    def chat_json(self, prompt: str, system_prompt: str = None, **kwargs) -> Optional[Dict[str, Any]]:
        """
        Sends a prompt expecting JSON back. Parses and returns dict.
        Returns None if response is not valid JSON.
        """
        import json
        
        logger.info("[OPENROUTER] chat_json called")
        raw = self.chat(prompt, system_prompt=system_prompt or "Respond only in valid JSON. No markdown.", **kwargs)
        
        if raw is None:
            logger.error("[OPENROUTER] No response from chat(), returning None.")
            return None
        
        # Strip markdown code fences if LLM adds them
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1]  # Remove first line
            if raw.endswith("```"):
                raw = raw[:-3]
            raw = raw.strip()
        
        try:
            result = json.loads(raw)
            logger.info("[OPENROUTER] Response parsed successfully")
            logger.info("[OPENROUTER] Executive Summary generated.")
            return result
        except json.JSONDecodeError as e:
            logger.exception("[OPENROUTER] JSON parsing failed.")
            logger.error(f"\n========== RAW RESPONSE ==========\n{raw}\n===============================\n")
            return None