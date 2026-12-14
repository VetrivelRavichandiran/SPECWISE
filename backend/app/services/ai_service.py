"""Optional LLM integration (Gemini or OpenAI-compatible).

All methods degrade gracefully: if no key is configured, the network fails, or
the response is not valid JSON, the caller falls back to the deterministic
engine. Nothing here fabricates results, and no secret reaches the frontend.
"""
import asyncio
import json
import logging
import time
from typing import Optional, List, Dict

import httpx

from app.core.config import settings

logger = logging.getLogger("specwise.ai")


def _strip_code_fence(text: str) -> str:
    """Remove ```json ... ``` fences that some models add around JSON."""
    cleaned = text.strip()
    if not cleaned.startswith("```"):
        return cleaned
    cleaned = cleaned.split("\n", 1)[-1]
    if cleaned.rstrip().endswith("```"):
        cleaned = cleaned.rstrip()[:-3]
    return cleaned.strip()


def _provider_error(body: str, status: int) -> str:
    """Short, readable reason from a provider error body (no secrets)."""
    try:
        payload = json.loads(body)
        message = payload.get("error", {}).get("message") or payload.get("message")
    except (json.JSONDecodeError, AttributeError):
        message = None
    message = (message or body or "no details").strip().replace("\n", " ")
    return f"Provider error {status}: {message[:300]}"


class AIService:
    def __init__(self):
        self.provider = settings.ai_provider
        self.enabled = settings.AI_ENABLED
        self.api_key = settings.GEMINI_API_KEY if self.provider == "gemini" else settings.OPENAI_API_KEY
        self.model = (settings.GEMINI_MODEL if self.provider == "gemini"
                      else settings.OPENAI_MODEL if self.provider == "openai" else "none")
        self.base_url = (
            settings.GEMINI_BASE_URL if self.provider == "gemini" else settings.OPENAI_BASE_URL
        ).rstrip("/")
        # Last provider error, shown by /api/analysis/ai-status and the settings page.
        self.last_error: Optional[str] = None
        self._health_cache: Optional[dict] = None
        self._health_cache_at: float = 0.0

    # ------------------------------------------------------------------ calls
    async def _call_gemini(self, system: str, user: str, json_mode: bool,
                           temperature: float) -> Optional[str]:
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": 4096,
                "responseMimeType": "application/json" if json_mode else "text/plain",
            },
        }
        headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}

        models = settings.gemini_model_list or [self.model]
        for model in models:
            url = f"{self.base_url}/models/{model}:generateContent"
            for attempt in range(settings.AI_MAX_RETRIES + 1):
                try:
                    async with httpx.AsyncClient(timeout=settings.AI_TIMEOUT_SECONDS) as client:
                        resp = await client.post(url, headers=headers, json=payload)
                    if resp.status_code == 404:
                        logger.warning("Gemini model %s not available, trying next", model)
                        break  # try the next model in the list
                    if resp.status_code == 429:
                        retry_after = float(resp.headers.get("retry-after", "3"))
                        await asyncio.sleep(min(retry_after, 10))
                        continue
                    if resp.status_code in (400, 401, 403):
                        # Wrong key, key restriction or malformed request: retrying will not help.
                        logger.error("Gemini rejected the request (%s): %s",
                                     resp.status_code, resp.text[:300])
                        self._health_cache = None
                        self.last_error = _provider_error(resp.text, resp.status_code)
                        return None
                    resp.raise_for_status()
                    data = resp.json()
                    self.model = model
                    self._health_cache = None
                    self.last_error = None
                    if data.get("promptFeedback", {}).get("blockReason"):
                        logger.warning("Gemini blocked the prompt: %s",
                                       data["promptFeedback"]["blockReason"])
                        return None
                    candidates = data.get("candidates") or []
                    if not candidates:
                        return None
                    parts = candidates[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts)
                    return text or None
                except (httpx.HTTPError, KeyError, ValueError) as exc:
                    logger.warning("Gemini request failed (%s, attempt %s): %s",
                                   model, attempt + 1, exc)
                    if attempt < settings.AI_MAX_RETRIES:
                        await asyncio.sleep(0.5 * (attempt + 1))
        return None

    async def _call_openai(self, system: str, user: str, json_mode: bool,
                           temperature: float) -> Optional[str]:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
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
                    if resp.status_code in (400, 401, 403):
                        logger.error("AI provider rejected the request (%s): %s",
                                     resp.status_code, resp.text[:300])
                        self._health_cache = None
                        self.last_error = _provider_error(resp.text, resp.status_code)
                        return None
                    resp.raise_for_status()
                    return resp.json()["choices"][0]["message"]["content"]
            except (httpx.HTTPError, KeyError, ValueError) as exc:
                logger.warning("AI request failed (attempt %s): %s", attempt + 1, exc)
                if attempt < settings.AI_MAX_RETRIES:
                    await asyncio.sleep(0.5 * (attempt + 1))
        return None

    async def _call_llm(self, messages: List[Dict[str, str]], json_mode: bool = True,
                        temperature: float = 0.2) -> Optional[dict]:
        """Run one completion. Returns parsed JSON (json_mode) or {"text": ...}."""
        if not self.enabled or not self.api_key:
            return None
        system = " ".join(m["content"] for m in messages if m["role"] == "system")
        user = "\n\n".join(m["content"] for m in messages if m["role"] != "system")

        if self.provider == "gemini":
            raw = await self._call_gemini(system, user, json_mode, temperature)
        else:
            raw = await self._call_openai(system, user, json_mode, temperature)

        if not raw:
            return None
        if not json_mode:
            return {"text": raw}
        try:
            return json.loads(_strip_code_fence(raw))
        except json.JSONDecodeError as exc:
            logger.warning("AI returned invalid JSON: %s", exc)
            return None

    # ------------------------------------------------------------- operations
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

    async def health(self) -> dict:
        """Small live check used by the settings page and /api/health."""
        now = time.monotonic()
        if (self._health_cache is not None
                and now - self._health_cache_at < 300):
            return self._health_cache
        if not self.enabled:
            result = {"enabled": False, "provider": "none", "model": None,
                      "ok": False, "detail": "No API key configured"}
            self._health_cache = result
            self._health_cache_at = now
            return result
        reply = await self._call_llm(
            [{"role": "system", "content": "Reply with JSON."},
             {"role": "user", "content": 'Return {"status":"ok"} as JSON.'}],
            json_mode=True, temperature=0)
        result = {"enabled": True, "provider": self.provider, "model": self.model,
                  "ok": reply is not None,
                  "detail": None if reply else (self.last_error or "The provider did not respond")}
        self._health_cache = result
        self._health_cache_at = now
        return result


ai_service = AIService()
