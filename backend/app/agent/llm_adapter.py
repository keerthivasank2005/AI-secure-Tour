"""Swappable LLM Provider Adapter (Gemini API behind a minimal Protocol)."""

from typing import Optional, Protocol

import httpx


class LLMProvider(Protocol):
    async def generate(self, system_prompt: str, user_message: str) -> Optional[str]:
        ...


class NullFallbackProvider:
    """Default safe provider when no API key is configured."""

    async def generate(self, system_prompt: str, user_message: str) -> Optional[str]:
        return None


class GeminiProvider:
    """Swappable Gemini REST API adapter (no heavy SDK required)."""

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash") -> None:
        self.api_key = api_key
        self.model = model

    async def generate(self, system_prompt: str, user_message: str) -> Optional[str]:
        if not self.api_key:
            return None
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        body = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_message}]}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 256},
        }
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                response = await client.post(url, json=body)
            if response.status_code != 200:
                return None
            data = response.json()
            candidates = data.get("candidates") or []
            if not candidates:
                return None
            parts = candidates[0].get("content", {}).get("parts") or []
            return parts[0].get("text") if parts else None
        except Exception:
            return None
