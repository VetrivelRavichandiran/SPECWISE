"""SPECWISE AI Service Layer - Provider-independent LLM integration"""
import json
import os
from typing import Optional, List, Dict, Any
from app.core.config import settings
import httpx


class AIService:
    """Provider-independent AI service with graceful fallback"""

    def __init__(self):
        self.enabled = settings.AI_ENABLED
        self.api_key = settings.OPENAI_API_KEY
        self.model = settings.OPENAI_MODEL
        self.base_url = "https://api.openai.com/v1"

    async def _call_llm(self, messages: List[Dict[str, str]], 
                        response_format: Optional[Dict] = None,
                        temperature: float = 0.3) -> Optional[Dict]:
        """Call the LLM API. Returns None on failure."""
        if not self.enabled or not self.api_key:
            return None

        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
                "response_format": {"type": "json_object"} if response_format else None
            }
            # Remove None response_format
            if payload["response_format"] is None:
                del payload["response_format"]

            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload
                )
                resp.raise_for_status()
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                return json.loads(content)
        except Exception as e:
            print(f"AI service error: {e}")
            return None

    async def extract_requirements(self, document_text: str, document_name: str) -> List[Dict]:
        """Extract structured requirements from document text"""
        if len(document_text) > 15000:
            document_text = document_text[:15000] + "\n\n[...document truncated for analysis...]"

        prompt = f"""You are a requirements analyst. Extract ALL distinct requirements from the following document.
For each requirement, provide:
- statement: Clear, concise requirement statement
- category: One of [functional, non-functional, performance, security, reliability, usability, technical, business, compliance]
- priority: One of [p1, p2, p3, p4] (p1=critical, p4=low)
- type: One of [shall, should, could, must]
- evidence: The exact quote from the source that supports this requirement

Return JSON with format: {{"requirements": [{{"statement": "...", "category": "...", "priority": "...", "type": "...", "evidence": "..."}}]}}

Document: {document_name}

Content:
{document_text}"""

        result = await self._call_llm([
            {"role": "system", "content": "You are a precise requirements extraction engine. Return valid JSON only."},
            {"role": "user", "content": prompt}
        ])

        if not result or "requirements" not in result:
            return self._fallback_requirements(document_text, document_name)

        requirements = []
        for i, r in enumerate(result.get("requirements", []), 1):
            if r.get("statement"):
                requirements.append({
                    "statement": r["statement"],
                    "category": r.get("category", "functional"),
                    "priority": r.get("priority", "p3"),
                    "type": r.get("type", "shall"),
                    "evidence": r.get("evidence", "")
                })
        return requirements

    async def detect_ambiguities(self, requirements: List[Dict]) -> List[Dict]:
        """Detect ambiguous requirements"""
        req_text = "\n".join([f"{i+1}. {r['statement']}" for i, r in enumerate(requirements)])

        prompt = f"""Identify requirements with ambiguous, vague, or subjective language.
Examples of ambiguity: "fast", "user-friendly", "multiple", "high availability", "soon".
For each ambiguous requirement, provide:
- index: The requirement number
- reason: Why it is ambiguous
- consequence: Potential negative outcome
- suggestion: A clearer, measurable alternative

Return JSON: {{"ambiguities": [{{"index": 1, "reason": "...", "consequence": "...", "suggestion": "..."}}]}}

Requirements:
{req_text}"""

        result = await self._call_llm([
            {"role": "system", "content": "You are an ambiguity detection engine. Return valid JSON only."},
            {"role": "user", "content": prompt}
        ])

        if not result or "ambiguities" not in result:
            return self._fallback_ambiguities(requirements)

        ambiguities = []
        for a in result.get("ambiguities", []):
            idx = a.get("index", 0)
            if 1 <= idx <= len(requirements):
                ambiguities.append({
                    "requirement_statement": requirements[idx - 1]["statement"],
                    "reason": a.get("reason", "Subjective or unclear language"),
                    "consequence": a.get("consequence", "May lead to different interpretations"),
                    "suggestion": a.get("suggestion", "Provide measurable criteria")
                })
        return ambiguities

    async def detect_contradictions(self, requirements: List[Dict]) -> List[Dict]:
        """Detect potentially contradictory requirements"""
        req_text = "\n".join([f"{i+1}. {r['statement']}" for i, r in enumerate(requirements)])

        prompt = f"""Identify pairs of requirements that may conflict or contradict each other.
For each potential contradiction, provide:
- index_a: First requirement number
- index_b: Second requirement number
- conflict: Explanation of the potential conflict
- resolution: Suggested way to resolve

Return JSON: {{"contradictions": [{{"index_a": 1, "index_b": 2, "conflict": "...", "resolution": "..."}}]}}

Requirements:
{req_text}"""

        result = await self._call_llm([
            {"role": "system", "content": "You are a contradiction detection engine. Return valid JSON only."},
            {"role": "user", "content": prompt}
        ])

        if not result or "contradictions" not in result:
            return []

        contradictions = []
        for c in result.get("contradictions", []):
            ia, ib = c.get("index_a", 0), c.get("index_b", 0)
            if 1 <= ia <= len(requirements) and 1 <= ib <= len(requirements):
                contradictions.append({
                    "requirement_a": requirements[ia - 1]["statement"],
                    "requirement_b": requirements[ib - 1]["statement"],
                    "conflict": c.get("conflict", "Potential inconsistency detected"),
                    "resolution": c.get("resolution", "Review and clarify both requirements")
                })
        return contradictions

    async def detect_missing(self, requirements: List[Dict]) -> List[Dict]:
        """Detect potentially missing requirements"""
        req_text = "\n".join([f"- {r['statement']}" for r in requirements])
        categories = set(r.get("category", "") for r in requirements)

        prompt = f"""Based on the extracted requirements below, identify potentially MISSING requirement areas.
Common areas to check: authentication, authorization, data protection, error handling,
performance, scalability, backup/recovery, accessibility, logging/monitoring, API behavior, testing.

For each missing area, provide:
- area: The missing requirement category
- why: Why this matters
- impact: Potential impact if missing
- suggestion: A suggested requirement statement
- priority: One of [p1, p2, p3, p4]

Only suggest areas that seem genuinely relevant to this project type.
Return JSON: {{"missing": [{{"area": "...", "why": "...", "impact": "...", "suggestion": "...", "priority": "..."}}]}}

Existing categories: {', '.join(categories) if categories else 'unknown'}
Requirements:
{req_text}"""

        result = await self._call_llm([
            {"role": "system", "content": "You are a completeness analysis engine. Return valid JSON only."},
            {"role": "user", "content": prompt}
        ])

        if not result or "missing" not in result:
            return self._fallback_missing(requirements)

        return result.get("missing", [])

    async def assess_risks(self, requirements: List[Dict], 
                           ambiguities: List[Dict],
                           contradictions: List[Dict],
                           missing: List[Dict]) -> List[Dict]:
        """Generate risk assessment from analysis results"""
        ctx = {
            "requirements_count": len(requirements),
            "ambiguities": len(ambiguities),
            "contradictions": len(contradictions),
            "missing": len(missing)
        }

        prompt = f"""Based on the analysis results, generate a structured risk assessment.
Analysis summary: {json.dumps(ctx)}

For each risk, provide:
- description: Clear risk statement
- category: Risk category (technical, requirement, schedule, security, etc.)
- likelihood: 1-5 (1=very low, 5=very high)
- impact: 1-5 (1=very low, 5=very high)
- mitigation: Recommended mitigation strategy

Severity is calculated as: likelihood * impact (1-4=low, 5-9=medium, 10-15=high, 16-25=critical)

Return JSON: {{"risks": [{{"description": "...", "category": "...", "likelihood": 3, "impact": 3, "mitigation": "..."}}]}}"""

        result = await self._call_llm([
            {"role": "system", "content": "You are a risk assessment engine. Return valid JSON only."},
            {"role": "user", "content": prompt}
        ])

        if not result or "risks" not in result:
            return self._fallback_risks(ctx)

        risks = []
        for r in result.get("risks", []):
            lik = int(r.get("likelihood", 3))
            imp = int(r.get("impact", 3))
            score = lik * imp
            if score >= 16:
                sev = "critical"
            elif score >= 10:
                sev = "high"
            elif score >= 5:
                sev = "medium"
            else:
                sev = "low"
            risks.append({
                "description": r.get("description", "Risk identified during analysis"),
                "category": r.get("category", "general"),
                "likelihood": lik,
                "impact": imp,
                "severity": sev,
                "mitigation": r.get("mitigation", "Further analysis required")
            })
        return risks

    async def chat(self, question: str, context: str) -> Dict:
        """Answer questions about project documents"""
        if len(context) > 12000:
            context = context[:12000] + "\n\n[...context truncated...]"

        prompt = f"""You are the SPECWISE AI Assistant. Answer the user's question using ONLY the information
from the project documents below. If the answer is not in the documents, say so clearly.

Question: {question}

Document content:
{context}

Provide a clear, concise answer. Cite specific parts of the document when possible."""

        result = await self._call_llm([
            {"role": "system", "content": "You are a helpful assistant for requirement analysis. Be precise and cite sources."},
            {"role": "user", "content": prompt}
        ])

        if result and "answer" in result:
            return {"answer": result["answer"], "is_confident": True}
        elif result:
            # Try to get content from raw response
            return {"answer": str(result), "is_confident": True}
        else:
            return {
                "answer": "I cannot answer this question as the AI service is currently unavailable. "
                         "Please configure an AI provider API key in the backend settings.",
                "is_confident": False
            }

    # --- Fallback methods when AI is unavailable ---
    def _fallback_requirements(self, text: str, doc_name: str) -> List[Dict]:
        """Generate basic requirements from text structure when AI is unavailable"""
        requirements = []
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        req_markers = ["shall", "should", "must", "will", "require", "need", "designed to", "capable of"]

        for i, line in enumerate(lines[:50]):  # Limit to first 50 relevant lines
            lower = line.lower()
            if any(m in lower for m in req_markers) and len(line) > 20:
                category = "functional"
                if any(w in lower for w in ["fast", "performance", "response", "speed"]):
                    category = "performance"
                elif any(w in lower for w in ["secure", "auth", "encrypt", "protect"]):
                    category = "security"
                elif any(w in lower for w in ["available", "reliable", "uptime", "backup"]):
                    category = "reliability"

                requirements.append({
                    "statement": line,
                    "category": category,
                    "priority": "p3",
                    "type": "shall",
                    "evidence": line[:100]
                })

        return requirements[:20]  # Cap at 20

    def _fallback_ambiguities(self, requirements: List[Dict]) -> List[Dict]:
        """Detect basic ambiguities using keyword matching"""
        vague_words = ["fast", "slow", "user-friendly", "easy", "multiple", "high", "low",
                       "soon", "quickly", "efficient", "robust", "scalable", "seamless",
                       "intuitive", "modern", "best", "good", "adequate", "sufficient"]
        ambiguities = []
        for i, r in enumerate(requirements):
            lower = r["statement"].lower()
            for word in vague_words:
                if word in lower:
                    ambiguities.append({
                        "requirement_statement": r["statement"],
                        "reason": f'Contains subjective term "{word}" without measurable criteria',
                        "consequence": "Developers may interpret this differently, leading to mismatched expectations",
                        "suggestion": f"Replace '{word}' with specific, measurable criteria"
                    })
                    break
        return ambiguities

    def _fallback_missing(self, requirements: List[Dict]) -> List[Dict]:
        """Suggest common missing requirements based on category coverage"""
        categories = set(r.get("category", "") for r in requirements)
        missing = []
        suggested = [
            ("security", "No explicit security requirements detected",
             "Security vulnerabilities could be exploited",
             "The system shall implement authentication and authorization for all user actions", "p1"),
            ("error handling", "No error handling requirements detected",
             "Users may encounter unhandled errors without guidance",
             "The system shall display meaningful error messages and log all errors", "p2"),
            ("data protection", "No data protection requirements detected",
             "Sensitive data may be exposed or lost",
             "The system shall encrypt sensitive data at rest and in transit", "p1"),
        ]
        for area, why, impact, suggestion, priority in suggested:
            if area not in categories:
                missing.append({"area": area, "why": why, "impact": impact,
                               "suggestion": suggestion, "priority": priority})
        return missing

    def _fallback_risks(self, ctx: Dict) -> List[Dict]:
        """Generate basic risks from analysis summary"""
        risks = []
        if ctx["ambiguities"] > 0:
            risks.append({
                "description": f"{ctx['ambiguities']} ambiguous requirement(s) may lead to misinterpretation",
                "category": "requirement quality",
                "likelihood": min(5, 2 + ctx["ambiguities"]),
                "impact": 4,
                "severity": "high" if ctx["ambiguities"] > 3 else "medium",
                "mitigation": "Clarify ambiguous requirements with stakeholders before development"
            })
        if ctx["contradictions"] > 0:
            risks.append({
                "description": f"{ctx['contradictions']} conflicting requirement(s) detected",
                "category": "requirement consistency",
                "likelihood": 4,
                "impact": 5,
                "severity": "high",
                "mitigation": "Resolve contradictions through stakeholder review and prioritization"
            })
        if ctx["missing"] > 0:
            risks.append({
                "description": f"{ctx['missing']} potentially missing requirement area(s) identified",
                "category": "completeness",
                "likelihood": 4,
                "impact": 4,
                "severity": "high",
                "mitigation": "Review missing areas with stakeholders and add to requirements"
            })
        return risks


# Singleton
ai_service = AIService()
