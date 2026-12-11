"""Deterministic requirement extraction from document text.

The extractor works without an external model. It splits pages into paragraphs
and sentences so that one paragraph with several independent obligations
produces several requirements. Every requirement keeps the exact source
sentence as evidence, plus the page number when the source format exposes it.
"""
import re
from app.services.text_utils import (
    BULLET_RE, normalize_ws, page_segments, split_sentences,
)

REQUIREMENT_MARKERS = (
    " shall ", " must ", " should ", " will ", " is required to ", " are required to ",
    " needs to ", " cannot ", " may not ", " is able to ", " is capable of ",
)
HEADING_RE = re.compile(r"^[A-Za-z0-9 ,&/()\-]{2,60}:\s*$")

CATEGORY_KEYWORDS = [
    ("security", ("authenticat", "authoriz", "password", "encrypt", "access control",
                  "permission", "token", "secure", "privacy", "vulnerab", "audit",
                  "login", "log in", "two-factor", "role-based")),
    ("performance", ("response time", "latency", "throughput", "millisecond", " ms ",
                     "concurrent", "performance", "requests per", "within ", "load",
                     "speed", "cpu", "memory usage")),
    ("reliability", ("availability", "uptime", "backup", "recover", "failover",
                     "reliable", "downtime", "retry", "fault", "resilien")),
    ("usability", ("user-friendly", "intuitive", "accessib", "usability", "responsive",
                   "easy to use", "interface", "screen reader", "keyboard")),
    ("compliance", ("gdpr", "iso ", "compliance", "regulat", "legal", "wcag",
                    "standard", "audit trail", "data retention")),
    ("business", ("revenue", "cost", "customer", "market", "business", "roi",
                  "subscription", "billing")),
    ("technical", ("api", "database", "architecture", "protocol", "server", "module",
                   "integration", "cache", "queue", "deployment")),
    ("non-functional", ("scalab", "maintainab", "portab", "compatib",
                        "modular", "extensib")),
]

SAFETY_KEYWORDS = ("safety", "hazard", "injury", "fail-safe", "fail safe", "emergency")
INTERFACE_KEYWORDS = ("api", "interface", "endpoint", "protocol", "mqtt", "http", "rest")
OPERATIONAL_KEYWORDS = ("deploy", "backup", "monitor", "log", "alert", "maintenance")


def _clean_statement(raw: str) -> str:
    text = BULLET_RE.sub("", raw.strip())
    text = re.sub(r"\s+", " ", text).strip()
    text = text.strip(" -;\t")
    return text


def _looks_like_requirement(text: str) -> bool:
    if len(text) < 15 or len(text.split()) < 3:
        return False
    if HEADING_RE.match(text):
        return False
    if text.isupper():
        return False
    lower = f" {text.lower()} "
    return any(marker in lower for marker in REQUIREMENT_MARKERS)


def _classify_category(statement: str) -> str:
    lower = f" {statement.lower()} "
    for category, keywords in CATEGORY_KEYWORDS:
        if any(keyword in lower for keyword in keywords):
            return category
    return "functional"


def _requirement_type(statement: str, category: str) -> str:
    lower = statement.lower()
    if any(k in lower for k in SAFETY_KEYWORDS):
        return "safety"
    if category == "security":
        return "security"
    if category == "performance":
        return "performance"
    if any(k in lower for k in INTERFACE_KEYWORDS):
        return "interface"
    if any(k in lower for k in OPERATIONAL_KEYWORDS):
        return "operational"
    if category in ("non-functional", "reliability", "usability", "compliance"):
        return "non-functional"
    return "functional"


def _priority(statement: str, category: str) -> str:
    lower = statement.lower()
    if any(k in lower for k in ("critical", "safety", "breach", "data loss")):
        return "p1"
    if category == "security" and ("must" in lower or "shall" in lower):
        return "p1"
    if category in ("security", "performance", "reliability") and ("must" in lower or "shall" in lower):
        return "p2"
    if "could" in lower or "may " in lower or "would be" in lower:
        return "p4"
    return "p3"


def _confidence(statement: str, page_number, has_measure: bool) -> float:
    score = 0.60
    lower = statement.lower()
    if "shall" in lower or "must" in lower:
        score += 0.12
    elif "should" in lower or "will" in lower:
        score += 0.05
    if has_measure:
        score += 0.12
    if page_number is not None:
        score += 0.08
    return round(min(0.97, score), 2)


def _paragraphs_for_page(content: str):
    """Yield paragraph strings while keeping numbered/bulleted items separate."""
    buffer = []

    def flush():
        nonlocal buffer
        if buffer:
            joined = normalize_ws(" ".join(buffer))
            if joined:
                yield joined
            buffer = []

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            yield from flush()
            continue
        if BULLET_RE.match(line):
            yield from flush()
            buffer.append(BULLET_RE.sub("", line))
            continue
        if HEADING_RE.match(line):
            yield from flush()
            yield line
            continue
        buffer.append(line)
    yield from flush()


def extract_requirements_from_document(text: str, document_name: str, document_id=None) -> list:
    """Extract requirements from one document, with page-aware evidence."""
    results = []
    seen = set()
    for page_number, content in page_segments(text or ""):
        for paragraph in _paragraphs_for_page(content):
            for sentence in split_sentences(paragraph):
                clean = _clean_statement(sentence)
                if not _looks_like_requirement(clean):
                    continue
                key = re.sub(r"[^a-z0-9 ]", "", clean.lower())
                key = re.sub(r"\s+", " ", key)[:120]
                if key in seen:
                    continue
                seen.add(key)
                category = _classify_category(clean)
                has_measure = bool(re.search(r"\d", clean)) or "within" in clean.lower()
                results.append({
                    "statement": clean,
                    "category": category,
                    "priority": _priority(clean, category),
                    "type": _requirement_type(clean, category),
                    "evidence": clean,
                    "page_number": page_number,
                    "document_id": document_id,
                    "document_name": document_name,
                    "confidence": _confidence(clean, page_number, has_measure),
                    "analysis_method": "rule",
                })
    return results
