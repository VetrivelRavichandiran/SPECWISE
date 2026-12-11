"""Explainable, heuristic requirement quality scoring.

The scores are deterministic heuristics designed to be transparent and
reproducible. They are NOT a substitute for expert review or a formal
standard such as ISO/IEC/IEEE 29148.
"""
import re

VAGUE_TERMS = {
    "fast", "quick", "quickly", "slow", "user-friendly", "easy", "easily",
    "intuitive", "seamless", "robust", "flexible", "modern", "efficient",
    "efficiently", "adequate", "sufficient", "appropriate", "reasonable",
    "acceptable", "optimal", "optimized", "minimal", "maximal", "significant",
    "several", "multiple", "various", "some", "many", "few", "often", "rarely",
    "high", "low", "large", "small", "soon", "promptly", "approximately",
    "etc", "and/or", "as needed", "if necessary", "where possible",
}
WEAK_MODALS = {"may", "might", "could", "should"}
STRONG_MODALS = {"shall", "must", "will", "is required to", "are required to"}
MEASURABLE_RE = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:%|percent|ms|milliseconds?|s|secs?|seconds?|minutes?|"
    r"hours?|days?|mb|gb|kb|tb|users?|transactions?|requests?|rps|qps|"
    r"concurrent|retries|attempts|years?)\b",
    re.IGNORECASE,
)
COMPARATOR_RE = re.compile(
    r"\b(?:within|at least|at most|no more than|no less than|not more than|"
    r"not less than|up to|greater than|less than|maximum|minimum|exactly|"
    r"per second|per minute|per hour|99\.?\d*%)\b",
    re.IGNORECASE,
)

DIMENSION_WEIGHTS = {
    "clarity": 0.20,
    "completeness": 0.20,
    "testability": 0.20,
    "consistency": 0.15,
    "traceability": 0.10,
    "measurability": 0.15,
}

# Terminology variants. The first form is treated as the preferred term.
TERM_VARIANTS = [
    ("log in", "login", "sign in", "signin"),
    ("email", "e-mail"),
    ("end user", "end-user", "user"),
    ("database", "data base", "db"),
    ("real-time", "real time"),
    ("24/7", "24x7"),
    ("encryption", "encrypting", "encrypted"),
    ("two-factor authentication", "2fa", "two factor authentication"),
]


def _words(text: str) -> list:
    return re.findall(r"[a-zA-Z0-9][a-zA-Z0-9'\-]*", text.lower())


def _clamp(value: float) -> float:
    return round(max(0.0, min(100.0, value)), 1)


def _issue(dimension, issue, suggestion, severity="medium") -> dict:
    return {"dimension": dimension, "issue": issue,
            "suggestion": suggestion, "severity": severity}


def _score_clarity(statement: str, issues: list) -> float:
    score = 100.0
    lower = statement.lower()
    words = _words(lower)
    found = sorted({w for w in words if w in VAGUE_TERMS})
    for term in found[:4]:
        score -= 15
        issues.append(_issue(
            "clarity",
            f'Subjective or unbounded term "{term}"',
            f'Replace "{term}" with a measurable value or a precise definition.',
            "high" if term in {"fast", "user-friendly", "efficient", "robust"} else "medium",
        ))
    if re.search(r"\betc\.?\b|and so on|among others", lower):
        score -= 10
        issues.append(_issue("clarity", "Open-ended list ('etc')",
                             "List the complete set of items or define how the set is determined."))
    return _clamp(score)


def _score_completeness(statement: str, has_measure: bool, issues: list) -> float:
    score = 100.0
    words = _words(statement)
    if len(words) < 6:
        score -= 35
        issues.append(_issue("completeness", "Statement is very short and lacks context",
                             "State the actor, the action, and the expected result."))
    elif len(words) < 10:
        score -= 15
        issues.append(_issue("completeness", "Statement lacks detail",
                             "Add the condition, object, and measurable outcome."))
    lower = statement.lower()
    if not any(m in lower for m in STRONG_MODALS) and not any(m in lower for m in WEAK_MODALS):
        score -= 12
        issues.append(_issue("completeness", "No clear obligation keyword",
                             'Use "shall" or "must" to state the obligation.'))
    if not has_measure:
        score -= 15
        issues.append(_issue("completeness", "No measurable acceptance criterion",
                             "Add a measurable criterion (for example a time limit or percentage)."))
    if len(words) > 45:
        score -= 8
        issues.append(_issue("completeness", "Statement mixes several ideas",
                             "Split this statement into separate requirements."))
    return _clamp(score)


def _score_testability(statement: str, has_measure: bool, issues: list) -> float:
    score = 100.0
    lower = statement.lower()
    action_verbs = ("shall", "must", "should", "will", "provide", "support", "allow",
                    "prevent", "store", "display", "calculate", "process", "return",
                    "authenticate", "encrypt", "log", "generate", "respond")
    if not any(v in lower for v in action_verbs):
        score -= 25
        issues.append(_issue("testability", "No observable action to test",
                             "Describe an observable behaviour that a test can verify."))
    if not has_measure:
        score -= 30
        issues.append(_issue("testability", "Cannot be verified objectively",
                             "Add a pass/fail condition that a test can check."))
    if any(w in _words(lower) for w in VAGUE_TERMS):
        score -= 15
    return _clamp(score)


def _score_measurability(statement: str, issues: list) -> float:
    if MEASURABLE_RE.search(statement):
        return 100.0
    if COMPARATOR_RE.search(statement):
        return 85.0
    lower = statement.lower()
    if any(k in lower for k in ("all", "every", "only", "none", "never", "always")):
        return 60.0
    issues.append(_issue("measurability", "No quantitative constraint",
                         "Add a number and unit, or a precise pass/fail condition."))
    return 35.0


def _score_traceability(has_evidence: bool, has_document: bool, has_page: bool, issues: list) -> float:
    if has_evidence and has_document and has_page:
        return 100.0
    if has_evidence and has_document:
        return 80.0
    if has_evidence:
        return 55.0
    issues.append(_issue("traceability", "No linked source evidence",
                         "Link this requirement to an exact quote in the source document."))
    return 20.0


def _dominant_variants(statements: list) -> dict:
    """Find the most-used form in each terminology group."""
    counts = {}
    for group in TERM_VARIANTS:
        group_counts = {term: 0 for term in group}
        for statement in statements:
            lower = statement.lower()
            for term in group:
                group_counts[term] += lower.count(term)
        if sum(group_counts.values()) > 0:
            counts[group] = max(group_counts, key=group_counts.get)
    return counts


def _score_consistency(statement: str, dominant: dict, issues: list) -> float:
    score = 100.0
    lower = statement.lower()
    for group, preferred in dominant.items():
        for term in group:
            if term == preferred:
                continue
            if re.search(r"\b" + re.escape(term) + r"\b", lower):
                score -= 12
                issues.append(_issue(
                    "consistency",
                    f'Uses "{term}" where the project also uses "{preferred}"',
                    f'Use one term consistently; prefer "{preferred}" or define both terms.',
                ))
                break
    return _clamp(score)


def score_requirement(statement: str, category: str, evidence, document_name,
                      page_number, all_statements=None, dominant_variants=None) -> dict:
    issues = []
    has_measure = bool(MEASURABLE_RE.search(statement) or COMPARATOR_RE.search(statement))
    has_evidence = bool(evidence)
    has_document = bool(document_name)
    has_page = page_number is not None

    dominant = dominant_variants if dominant_variants is not None else _dominant_variants(
        all_statements or [statement])

    scores = {
        "clarity": _score_clarity(statement, issues),
        "completeness": _score_completeness(statement, has_measure, issues),
        "testability": _score_testability(statement, has_measure, issues),
        "consistency": _score_consistency(statement, dominant, issues),
        "traceability": _score_traceability(has_evidence, has_document, has_page, issues),
        "measurability": _score_measurability(statement, issues),
    }
    total = sum(scores[k] * DIMENSION_WEIGHTS[k] for k in DIMENSION_WEIGHTS)
    return {
        "scores": scores,
        "quality_score": round(total, 1),
        "issues": issues,
    }


def build_quality_summary(requirements: list) -> dict:
    """Build a project-level summary from Requirement ORM objects or dicts."""

    def get(obj, key, default=None):
        if isinstance(obj, dict):
            return obj.get(key, default)
        return getattr(obj, key, default)

    reqs = list(requirements)
    count = len(reqs)
    if not count:
        return {
            "project_score": 0.0, "requirement_count": 0,
            "dimensions": {k: 0.0 for k in DIMENSION_WEIGHTS},
            "by_category": [], "lowest": [], "weaknesses": [],
            "recommendations": [],
            "methodology": "Heuristic scoring across clarity, completeness, testability, "
                           "consistency, traceability and measurability. Not an external "
                           "standard or expert assessment.",
        }

    dims = {k: round(sum(get(r, f"{k}_score", 0) or 0 for r in reqs) / count, 1)
            for k in DIMENSION_WEIGHTS}
    project_score = round(sum((get(r, "quality_score", 0) or 0) for r in reqs) / count, 1)

    categories = {}
    for r in reqs:
        cat = get(r, "category", "functional")
        if hasattr(cat, "value"):
            cat = cat.value
        categories.setdefault(cat, []).append(get(r, "quality_score", 0) or 0)
    by_category = [
        {"category": cat, "count": len(values),
         "avg_score": round(sum(values) / len(values), 1)}
        for cat, values in sorted(categories.items())
    ]

    lowest = sorted(
        [{"id": get(r, "external_id"), "statement": get(r, "statement"),
          "score": get(r, "quality_score", 0) or 0,
          "category": get(r, "category")} for r in reqs],
        key=lambda x: x["score"],
    )[:5]

    weakness_counts = {}
    recommendations = {}
    for r in reqs:
        for issue in (get(r, "quality_issues") or []):
            key = (issue.get("dimension"), issue.get("issue"))
            weakness_counts[key] = weakness_counts.get(key, 0) + 1
            rec_key = issue.get("suggestion")
            if rec_key:
                recommendations.setdefault(rec_key, {"suggestion": rec_key,
                                                     "dimension": issue.get("dimension"),
                                                     "affected": 0})
                recommendations[rec_key]["affected"] += 1

    weaknesses = [
        {"dimension": k[0], "issue": k[1], "count": v}
        for k, v in sorted(weakness_counts.items(), key=lambda kv: -kv[1])
    ][:10]
    recs = sorted(recommendations.values(), key=lambda x: -x["affected"])[:8]

    return {
        "project_score": project_score,
        "requirement_count": count,
        "dimensions": dims,
        "by_category": by_category,
        "lowest": lowest,
        "weaknesses": weaknesses,
        "recommendations": recs,
        "methodology": "Heuristic scoring across clarity, completeness, testability, "
                       "consistency, traceability and measurability. Scores are calculated "
                       "from the requirement text and its source evidence. They are not an "
                       "external standard or an expert assessment.",
    }
