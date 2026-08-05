import requests
import logging
import os
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class OpenRouterClient:
    """
    The ONLY file in the entire repo that talks to the internet for LLM.
    If you want to switch providers, change ONLY this file.
    """
    
    BASE_URL = "https://openrouter.ai/api/v1/chat/completions"
    
    def __init__(self, api_key: Optional[str] = None, default_model: str = "openai/gpt-4o-mini"):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        self.default_model = default_model
        
        if not self.api_key:
            logger.warning("OPENROUTER_API_KEY not set. LLM features will use heuristic fallback.")
    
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
    ) -> Optional[str]:
        """
        Sends a prompt to OpenRouter and returns the raw text response.
        Returns None if anything fails (never raises exceptions).
        """
        if not self.is_available:
            return None
        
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
        }
        
        try:
            response = requests.post(
                self.BASE_URL,
                headers=headers,
                json=payload,
                timeout=timeout,
            )
            response.raise_for_status()
            
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            return content.strip()
            
        except requests.exceptions.Timeout:
            logger.error("OpenRouter request timed out.")
            return None
        except requests.exceptions.HTTPError as e:
            logger.error(f"OpenRouter HTTP error: {e.response.status_code} - {e.response.text}")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"OpenRouter request failed: {e}")
            return None
        except (KeyError, IndexError) as e:
            logger.error(f"Unexpected OpenRouter response structure: {e}")
            return None
    
    def chat_json(self, prompt: str, system_prompt: str = None, **kwargs) -> Optional[Dict[str, Any]]:
        """
        Sends a prompt expecting JSON back. Parses and returns dict.
        Returns None if response is not valid JSON.
        """
        import json
        
        raw = self.chat(prompt, system_prompt=system_prompt or "Respond only in valid JSON. No markdown.", **kwargs)
        
        if raw is None:
            return None
        
        # Strip markdown code fences if LLM adds them
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1]  # Remove first line
            if raw.endswith("```"):
                raw = raw[:-3]
            raw = raw.strip()
        
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            logger.error(f"LLM returned invalid JSON: {e}\nRaw: {raw[:200]}")
            return None