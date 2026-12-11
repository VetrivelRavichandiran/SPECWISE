"""Optional LLM integration.

All methods degrade gracefully: if no key is configured, the network fails, or
the response is not valid JSON, the caller falls back to the deterministic
engine. Nothing here fabricates results, and no secret reaches the frontend.
"""
import asyncio
import json
import logging
from typing import Optional, List, Dict

import httpx

from app.core.config import settings

logger = logging.getLogger("specwise.ai")


class AIService:
    def __init__(self):
        self.enabled = settings.AI_ENABLED
        self.api_key = settings.OPENAI_API_KEY
        self.model = settings.OPENAI_MODEL
        self.base_url = settings.OPENAI_BASE_URL.rstrip("/")

    async def _call_llm(self, messages: List[Dict[str, str]],
                        json_mode: bool = True,
                        temperature: float = 0.2) -> Optional[dict]:
        if not self.enabled or not self.api_key:
            return None
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        for attempt in range(settings.AI_MAX_RETRIES + 1):
            try:
                async with httpx.AsyncClient(timeout=settings.AI_TIMEOUT_SECONDS) as client:
                    resp = await client.post(
                        f"{self.base_url}/chat/completions",
                        headers={"Authorization": f"Bearer {self.api_key}",
                                 "Content-Type": "application/json"},
                        json=payload,
                    )
                    if resp.status_code == 429:
                        retry_after = float(resp.headers.get("retry-after", "2"))
                        await asyncio.sleep(min(retry_after, 5))
                        continue
                    resp.raise_for_status()
                    content = resp.json()["choices"][0]["message"]["content"]
                    if json_mode:
                        return json.loads(content)
                    return {"text": content}
            except (httpx.HTTPError, KeyError, ValueError, json.JSONDecodeError) as exc:
                logger.warning("AI request failed (attempt %s): %s", attempt + 1, exc)
                if attempt < settings.AI_MAX_RETRIES:
                    await asyncio.sleep(0.5 * (attempt + 1))
        return None

    async def extract_requirements_from_text(self, text: str, document_name: str) -> List[Dict]:
        """Ask the model for requirements with exact supporting quotes.

        The caller must verify every quote against the document before it is
        stored as evidence.
        """
        if not text.strip():
            return []
        excerpt = text[:16000]
        prompt = (
            "Extract each distinct requirement from the document below. "
            "Split paragraphs that contain several independent obligations. "
            'Return JSON: {"requirements":[{"statement":"...","category":'
            '"functional|non-functional|performance|security|reliability|usability|'
            'technical|business|compliance","priority":"p1|p2|p3|p4",'
            '"type":"functional|non-functional|performance|safety|security|interface|operational",'
            '"quote":"exact text copied from the document"}]}. '
            "The quote MUST be an exact substring of the document. "
            "Do not invent quotes. Do not add requirements that are not in the document.\n\n"
            f"Document: {document_name}\n\n{excerpt}"
        )
        result = await self._call_llm([
            {"role": "system", "content": "You are a precise requirements extraction engine. Return JSON only."},
            {"role": "user", "content": prompt},
        ])
        if not result or not isinstance(result.get("requirements"), list):
            return []
        cleaned = []
        for item in result["requirements"]:
            if not isinstance(item, dict) or not item.get("statement"):
                continue
            cleaned.append({
                "statement": str(item["statement"]).strip(),
                "category": item.get("category", "functional"),
                "priority": item.get("priority", "p3"),
                "type": item.get("type", "functional"),
                "evidence": item.get("quote"),
                "analysis_method": "llm",
            })
        return cleaned

    async def answer(self, question: str, context: str) -> Optional[str]:
        if not context.strip():
            return None
        prompt = (
            "Answer the question using ONLY the project context below. "
            "Cite requirement IDs when you use them. If the answer is not present, "
            "say exactly that the information is not available in the project data.\n\n"
            f"Question: {question}\n\nProject context:\n{context[:14000]}"
        )
        result = await self._call_llm([
            {"role": "system", "content": "You are SPECWISE, a grounded requirements assistant. Never invent facts."},
            {"role": "user", "content": prompt},
        ], json_mode=False)
        if not result:
            return None
        return result.get("text")


ai_service = AIService()
