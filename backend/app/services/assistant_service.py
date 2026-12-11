"""Project-aware assistant with a grounded, deterministic fallback.

The fallback answers only from stored requirements, findings, risks and
document excerpts. It never claims to have read a document that is not in the
project.
"""
import re

from app.services.ai_service import ai_service

STOPWORDS = {"the", "a", "an", "is", "are", "what", "which", "how", "many",
             "much", "of", "to", "in", "on", "for", "and", "or", "do", "does",
             "with", "about", "me", "show", "tell", "list", "all", "there",
             "have", "has", "any", "our", "project", "system", "please", "can"}


def _tokens(text: str) -> set:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {w for w in words if w not in STOPWORDS and len(w) > 1}


def _fmt_requirements(reqs: list, limit: int = 6) -> str:
    lines = []
    for req in reqs[:limit]:
        page = f", page {req.page_number}" if req.page_number else ", page unavailable"
        lines.append(f"- {req.external_id} ({req.category}): {req.statement} "
                     f"[source: {req.source_location or 'unknown'}{page}]")
    return "\n".join(lines)


def _build_context(db, project, requirements, findings, risks, docs) -> str:
    parts = [f"Project: {project.name}", f"Description: {project.description or 'none'}"]
    parts.append("Requirements:\n" + "\n".join(
        f"{r.external_id} [{r.category}] {r.statement}" for r in requirements[:60]))
    parts.append("Findings:\n" + "\n".join(
        f"{f.external_id} [{f.finding_type.value}/{f.severity.value}] {f.title}: {f.description}"
        for f in findings[:40]))
    parts.append("Risks:\n" + "\n".join(
        f"{r.external_id} [{r.severity.value}] {r.description}" for r in risks[:30]))
    for doc in docs[:3]:
        parts.append(f"Document {doc.original_filename} excerpt:\n{(doc.extracted_text or '')[:2500]}")
    return "\n\n".join(parts)


async def answer_project_question(db, project, question: str) -> dict:
    from app.models import Requirement, Finding, Risk, Document, DocumentStatus

    requirements = db.query(Requirement).filter(
        Requirement.project_id == project.id).order_by(Requirement.external_id).all()
    findings = db.query(Finding).filter(Finding.project_id == project.id).all()
    risks = db.query(Risk).filter(Risk.project_id == project.id).all()
    docs = db.query(Document).filter(
        Document.project_id == project.id,
        Document.status == DocumentStatus.PROCESSED).all()

    lower = question.lower()
    sources = []
    method = "rule"

    if not requirements and not docs:
        return {
            "answer": "This project has no processed documents or requirements yet. "
                      "Upload a specification and run the analysis first.",
            "sources": [], "is_confident": False, "method": method,
        }

    # --- Intent routing over stored data ---
    if any(word in lower for word in ("conflict", "contradict", "duplicate", "inconsisten")):
        matches = [f for f in findings if f.finding_type.value == "contradiction"]
        if matches:
            body = "\n".join(
                f"- {f.external_id} ({f.severity.value}, {f.subtype or 'conflict'}): "
                f"{f.description}" for f in matches[:8])
            answer = f"I found {len(matches)} conflict or duplicate finding(s):\n{body}"
        else:
            answer = ("No contradiction or duplicate findings are stored for this project. "
                      "This does not prove the requirements are consistent; run the analysis again.")
        sources = [{"type": "finding", "id": f.external_id, "label": f.title}
                   for f in matches[:8]]
        return {"answer": answer, "sources": sources,
                "is_confident": True, "method": method}

    if "missing" in lower or "gap" in lower:
        matches = [f for f in findings if f.finding_type.value == "missing"]
        if matches:
            answer = "The analysis reports these coverage gaps:\n" + "\n".join(
                f"- {f.external_id}: {f.title} — {f.description}" for f in matches[:8])
        else:
            answer = "No missing-requirement findings are stored for this project."
        sources = [{"type": "finding", "id": f.external_id, "label": f.title}
                   for f in matches[:8]]
        return {"answer": answer, "sources": sources,
                "is_confident": True, "method": method}

    if "risk" in lower:
        ordered = sorted(risks, key=lambda r: r.likelihood * r.impact, reverse=True)
        if ordered:
            answer = "Risks ordered by likelihood × impact:\n" + "\n".join(
                f"- {r.external_id} ({r.severity.value}, L{r.likelihood}/I{r.impact}): "
                f"{r.description}" for r in ordered[:8])
        else:
            answer = "No risks are stored for this project yet. Run the analysis first."
        sources = [{"type": "risk", "id": r.external_id, "label": r.description}
                   for r in ordered[:8]]
        return {"answer": answer, "sources": sources,
                "is_confident": True, "method": method}

    if any(word in lower for word in ("how many", "count", "total", "summary", "overview")):
        unresolved = [f for f in findings if getattr(f, "status", "open") in ("open", "under_review")]
        avg = round(sum(r.quality_score or 0 for r in requirements) / len(requirements), 1) if requirements else 0
        answer = (f"The project has {len(docs)} processed document(s), {len(requirements)} requirement(s), "
                  f"{len(findings)} finding(s) ({len(unresolved)} open), {len(risks)} risk(s), and an "
                  f"average requirement quality score of {avg}/100.")
        return {"answer": answer, "sources": [], "is_confident": True, "method": method}

    # --- Category / keyword retrieval ---
    category_map = {
        "security": ("security", "authenticat", "password", "encrypt"),
        "performance": ("performance", "speed", "latency", "response"),
        "reliability": ("reliabilit", "availability", "uptime", "backup"),
        "usability": ("usability", "accessib", "user-friendly"),
        "compliance": ("compliance", "regulat", "gdpr"),
    }
    selected = []
    for category, keywords in category_map.items():
        if any(k in lower for k in keywords):
            selected = [r for r in requirements
                        if (r.category.value if hasattr(r.category, "value") else r.category) == category]
            break

    if not selected:
        question_tokens = _tokens(question)
        scored = []
        for req in requirements:
            overlap = len(question_tokens & _tokens(req.statement))
            if overlap:
                scored.append((overlap, req))
        scored.sort(key=lambda x: x[0], reverse=True)
        selected = [req for _, req in scored]

    if selected:
        answer = ("I found these requirements in the project data that match your question:\n"
                  + _fmt_requirements(selected))
        sources = [{"type": "requirement", "id": r.external_id,
                    "label": r.statement,
                    "detail": f"{r.source_location or 'unknown source'}"
                              + (f", page {r.page_number}" if r.page_number else ", page unavailable")}
                   for r in selected[:6]]
    else:
        answer = ("I could not find project data that answers this question. The stored "
                  "requirements and processed documents do not contain a matching statement.")
        sources = []

    # Optionally improve the answer with an LLM, but keep the deterministic
    # answer if the model is unavailable.
    if ai_service.enabled:
        context = _build_context(db, project, requirements, findings, risks, docs)
        llm_answer = await ai_service.answer(question, context)
        if llm_answer:
            return {"answer": llm_answer, "sources": sources,
                    "is_confident": True, "method": "llm"}

    return {"answer": answer, "sources": sources,
            "is_confident": bool(selected), "method": method}
