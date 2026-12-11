"""Text extraction helpers: page mapping, sentence splitting, normalisation."""
import re

PAGE_MARKER_RE = re.compile(r"---\s*Page\s+(\d+)\s*---", re.IGNORECASE)
BULLET_RE = re.compile(r"^\s*(?:[-*\u2022\u25cf]|\(?\d{1,3}[.)])\s+")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\"'])")


def normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def split_sentences(text: str) -> list:
    parts = SENTENCE_SPLIT_RE.split(text)
    return [p.strip() for p in parts if p and p.strip()]


def page_segments(text: str) -> list:
    """Return (page_number, content) segments for text with page markers.

    Text from DOCX/TXT has no page markers, so a single segment with page None
    is returned. Page numbers are never invented.
    """
    if not text:
        return []
    matches = list(PAGE_MARKER_RE.finditer(text))
    if not matches:
        return [(None, text)]
    segments = []
    for i, match in enumerate(matches):
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        segments.append((int(match.group(1)), text[start:end]))
    # Text before the first marker has no page number.
    prefix = text[: matches[0].start()].strip()
    if prefix:
        segments.insert(0, (None, prefix))
    return segments


def page_for_quote(text: str, quote: str):
    """Find the page number containing *quote*.

    Returns ``(page_number_or_None, found)``. ``found`` is False when the quote
    is not present, in which case the caller must not treat it as evidence.
    """
    if not text or not quote:
        return None, False
    needle = normalize_ws(quote)
    if not needle:
        return None, False
    for page_no, content in page_segments(text):
        if needle in normalize_ws(content):
            return page_no, True
    return None, False


def extract_objects(statement: str) -> list:
    """Very small noun-phrase heuristic used for dependency matching."""
    tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9_-]+", statement.lower())
    stop = {"the", "a", "an", "system", "shall", "must", "should", "will", "be",
            "to", "of", "and", "or", "for", "with", "on", "in", "by", "is", "are",
            "it", "this", "that", "all", "any", "each", "user", "users"}
    return [t for t in tokens if t not in stop]
