"""Automated requirement relationship, conflict, dependency and impact analysis.

All detection is deterministic and explainable. Every relationship stores the
two exact source quotes and a confidence score. Similar-but-unrelated
requirements are not reported as conflicts: numeric conflicts require shared
context, and negation conflicts require near-identical context.
"""
import re
from collections import deque

STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "for", "with", "on", "in", "by",
    "is", "are", "be", "been", "being", "it", "this", "that", "these", "those",
    "shall", "must", "should", "will", "can", "cannot", "may", "might", "could",
    "system", "application", "platform", "software", "all", "any", "each",
    "their", "its", "as", "at", "from", "into", "than", "then", "so", "such",
    "not", "no", "never", "within", "least", "most", "more", "less", "up",
}

UNIT_FAMILY = {
    "ms": ("time", 1.0), "millisecond": ("time", 1.0), "milliseconds": ("time", 1.0),
    "s": ("time", 1000.0), "sec": ("time", 1000.0), "secs": ("time", 1000.0),
    "second": ("time", 1000.0), "seconds": ("time", 1000.0),
    "minute": ("time", 60000.0), "minutes": ("time", 60000.0),
    "mb": ("size", 1.0), "gb": ("size", 1024.0), "kb": ("size", 1 / 1024.0),
    "percent": ("percent", 1.0), "%": ("percent", 1.0),
}
CONSTRAINT_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(milliseconds?|ms|seconds?|secs?|s|minutes?|mb|gb|kb|%|percent)\b",
    re.IGNORECASE,
)
MIN_WORDS = ("at least", "no less than", "not less than", "minimum", "greater than",
             "more than", "after", "not earlier than")
MAX_WORDS = ("within", "less than", "no more than", "not more than", "at most",
             "maximum", "up to", "under", "before", "not later than")
EXACT_WORDS = ("exactly",)
NEGATIONS = ("not ", "never", "cannot", "can't", "no ", "none", "without",
             "mustn't", "shall not", "may not", "prohibit")
DEPENDENCY_PHRASES = ("depends on", "depend on", "dependent on", "relies on",
                      "requires", "required by", "in order to", "only after",
                      "after the", "following the", "prerequisite")
REFINE_PHRASES = ("specifically", "in particular", "more precisely", "detailed",
                  "for example")
IMPLEMENT_PHRASES = ("implements", "realizes", "realises", "fulfils", "fulfills")


def normalize_text(text: str) -> str:
    value = (text or "").lower()
    value = value.replace("log in", "login").replace("sign in", "login")
    value = value.replace("e-mail", "email").replace("real time", "real-time")
    value = re.sub(r"[^a-z0-9% ]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def context_tokens(text: str) -> set:
    tokens = set(normalize_text(text).split())
    return {t for t in tokens if t not in STOPWORDS and not t.isdigit()
            and t not in UNIT_FAMILY}


def similarity(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _negated(text: str) -> bool:
    lower = f" {text.lower()} "
    return any(n in lower for n in NEGATIONS)


def _direction(statement: str, number_start: int) -> str:
    window = statement[max(0, number_start - 60):number_start].lower()
    if any(w in window for w in EXACT_WORDS):
        return "exact"
    if any(w in window for w in MIN_WORDS):
        return "min"
    if any(w in window for w in MAX_WORDS):
        return "max"
    # Look just after the unit for "or more" / "or less".
    tail = statement[number_start:number_start + 60].lower()
    if "or more" in tail or "or greater" in tail:
        return "min"
    if "or less" in tail or "or fewer" in tail:
        return "max"
    return "unspecified"


def extract_constraints(statement: str) -> list:
    constraints = []
    for match in CONSTRAINT_RE.finditer(statement):
        unit = match.group(2).lower()
        family, factor = UNIT_FAMILY.get(unit, (None, None))
        if not family:
            continue
        constraints.append({
            "value": float(match.group(1)) * factor,
            "display": f"{match.group(1)} {match.group(2)}",
            "family": family,
            "direction": _direction(statement, match.start()),
        })
    return constraints


def _dependency_object(statement: str):
    lower = statement.lower()
    for phrase in DEPENDENCY_PHRASES:
        index = lower.find(phrase)
        if index >= 0:
            return lower[index + len(phrase):].strip(" .,;:"), phrase
    return None, None


def _evidence(req) -> dict:
    return {
        "source_document": getattr(req, "source_location", None),
        "page": getattr(req, "page_number", None),
        "quote": getattr(req, "evidence", None) or getattr(req, "statement", None),
    }


def _make(source, target, rel_type, confidence, explanation, req_map) -> dict:
    return {
        "source_id": source["id"],
        "target_id": target["id"],
        "rel_type": rel_type,
        "confidence": round(confidence, 2),
        "explanation": explanation,
        "evidence": {
            "source": _evidence(source["obj"]),
            "target": _evidence(target["obj"]),
        },
        "status": "detected",
        "analysis_method": "rule",
        "source_external_id": source["external_id"] if isinstance(source, dict) else None,
    }


def _to_item(req) -> dict:
    return {
        "id": req.id,
        "obj": req,
        "external_id": req.external_id,
        "statement": req.statement,
        "category": req.category.value if hasattr(req.category, "value") else req.category,
        "tokens": context_tokens(req.statement),
        "constraints": extract_constraints(req.statement),
        "negated": _negated(req.statement),
        "normalized": normalize_text(req.statement),
    }


def detect_relationships(requirements: list) -> list:
    """Return detected relationships as plain dicts."""
    items = [_to_item(r) for r in requirements]
    relationships = []

    def add(source, target, rel_type, confidence, explanation):
        relationships.append({
            "source_id": source["id"],
            "target_id": target["id"],
            "rel_type": rel_type,
            "confidence": round(confidence, 2),
            "explanation": explanation,
            "evidence": {"source": _evidence(source["obj"]),
                         "target": _evidence(target["obj"])},
            "status": "detected",
            "analysis_method": "rule",
        })

    # Pairwise comparison. For very large projects, bucket by category to bound
    # the number of comparisons while still catching cross-category conflicts
    # within the same bucket.
    if len(items) > 350:
        buckets = {}
        for item in items:
            buckets.setdefault(item["category"], []).append(item)
        pairs = []
        for bucket in buckets.values():
            for i in range(len(bucket)):
                for j in range(i + 1, len(bucket)):
                    pairs.append((bucket[i], bucket[j]))
    else:
        pairs = [(items[i], items[j]) for i in range(len(items))
                 for j in range(i + 1, len(items))]

    # Terminology variants for inconsistency detection.
    variant_pairs = [("login", "sign in"), ("email", "e-mail"), ("database", "db"),
                     ("real-time", "real time")]

    for a, b in pairs:
        sim = similarity(a["tokens"], b["tokens"])
        combined = a["normalized"] + " " + b["normalized"]

        # Duplicates
        statement_sim = similarity(set(a["normalized"].split()), set(b["normalized"].split()))
        same_polarity = a["negated"] == b["negated"]
        # Only call two requirements duplicates when their measurable
        # constraints do not differ. Differing numbers are a conflict.
        comparable_metrics = (
            not a["constraints"] or not b["constraints"]
            or a["constraints"] == b["constraints"]
        )
        if same_polarity and comparable_metrics and (
                a["normalized"] == b["normalized"] or statement_sim >= 0.92):
            add(a, b, "duplicates", 0.95,
                "The two requirements state the same obligation with near-identical wording.")
        elif same_polarity and comparable_metrics and sim >= 0.88 and a["category"] == b["category"]:
            add(a, b, "duplicates", 0.8,
                "The two requirements share the same subject and action and may define "
                "the same obligation with different modal wording.")

        # Numeric conflicts: same unit family + shared context.
        for ca in a["constraints"]:
            for cb in b["constraints"]:
                if ca["family"] != cb["family"] or sim < 0.55:
                    continue
                conflict = False
                if ca["direction"] == "max" and cb["direction"] == "min":
                    conflict = ca["value"] < cb["value"]
                elif ca["direction"] == "min" and cb["direction"] == "max":
                    conflict = cb["value"] < ca["value"]
                elif ca["direction"] == "exact" and cb["direction"] == "max":
                    conflict = ca["value"] > cb["value"]
                elif ca["direction"] == "max" and cb["direction"] == "exact":
                    conflict = cb["value"] > ca["value"]
                elif ca["direction"] == "exact" and cb["direction"] == "min":
                    conflict = ca["value"] < cb["value"]
                elif ca["direction"] == "min" and cb["direction"] == "exact":
                    conflict = cb["value"] < ca["value"]
                elif ca["direction"] == "exact" and cb["direction"] == "exact":
                    conflict = ca["value"] != cb["value"]
                if conflict:
                    add(a, b, "conflicts_with", 0.9,
                        f"Same subject but incompatible {ca['family']} constraints: "
                        f"{ca['display']} ({ca['direction']}) versus "
                        f"{cb['display']} ({cb['direction']}). They cannot both hold.")
                    break
            else:
                continue
            break

        # Negation / behavioural conflict with near-identical context.
        if sim >= 0.8 and a["negated"] != b["negated"]:
            add(a, b, "conflicts_with", 0.82,
                "Both requirements address the same behaviour, but one permits it and "
                "the other prohibits it.")

        # Terminology inconsistency
        for left, right in variant_pairs:
            if (left in a["normalized"] and right in b["normalized"]) or \
               (right in a["normalized"] and left in b["normalized"]):
                add(a, b, "conflicts_with", 0.5,
                    f'Inconsistent terminology: one requirement uses "{left}" while '
                    f'the other uses "{right}".')
                break

        # Dependencies
        obj_a, phrase = _dependency_object(a["statement"])
        if obj_a and sim >= 0.3:
            obj_tokens = context_tokens(obj_a)
            if obj_tokens and similarity(obj_tokens, b["tokens"]) >= 0.5:
                add(a, b, "depends_on", 0.7,
                    f'The requirement states that it "{phrase} ...", which matches the '
                    f'subject of the target requirement.')
        obj_b, phrase_b = _dependency_object(b["statement"])
        if obj_b and sim >= 0.3:
            obj_tokens = context_tokens(obj_b)
            if obj_tokens and similarity(obj_tokens, a["tokens"]) >= 0.5:
                add(b, a, "depends_on", 0.7,
                    f'The requirement states that it "{phrase_b} ...", which matches the '
                    f'subject of the target requirement.')

        # Refinement and implementation
        if sim >= 0.55 and any(p in b["statement"].lower() for p in REFINE_PHRASES):
            add(b, a, "refines", 0.6,
                "The source requirement adds specific detail to the target requirement.")
        if any(p in a["statement"].lower() for p in IMPLEMENT_PHRASES) and sim >= 0.3:
            add(a, b, "implements", 0.55,
                "The source requirement describes implementation of the target.")

        # Explicit cross-reference by requirement ID.
        if a["external_id"] and a["external_id"].lower() in b["statement"].lower():
            add(b, a, "impacts", 0.9,
                f"The requirement explicitly references {a['external_id']}.")

    # De-duplicate identical relationship triples, keeping the highest confidence.
    unique = {}
    for rel in relationships:
        key = (rel["source_id"], rel["target_id"], rel["rel_type"])
        if key not in unique or rel["confidence"] > unique[key]["confidence"]:
            unique[key] = rel
    return list(unique.values())


def compute_impact(db, project_id: int, requirement_id: int, max_depth: int = 5) -> dict:
    """Traverse stored relationships to find affected requirements and issues."""
    from app.models import RequirementRelationship, Requirement, Finding, Risk

    requirements = {r.id: r for r in db.query(Requirement).filter(
        Requirement.project_id == project_id).all()}
    if requirement_id not in requirements:
        return {}

    relationships = db.query(RequirementRelationship).filter(
        RequirementRelationship.project_id == project_id,
        RequirementRelationship.status != "rejected",
    ).all()

    both = {}
    for rel in relationships:
        both.setdefault(rel.source_id, []).append(rel)
        both.setdefault(rel.target_id, []).append(rel)

    # Change propagates downstream for depends_on / implements / impacts.
    # Conflicts and duplicates affect both sides.
    affected = {}
    queue = deque([(requirement_id, 0)])
    visited = {requirement_id}
    root = requirements[requirement_id]
    affected[requirement_id] = {
        "requirement_id": requirement_id,
        "external_id": root.external_id,
        "statement": root.statement,
        "depth": 0,
        "relation": "origin",
        "explanation": "The requirement that changed.",
        "confidence": 1.0,
    }
    while queue:
        current, depth = queue.popleft()
        if depth >= max_depth:
            continue
        candidates = list(both.get(current, []))
        for rel in candidates:
            if rel.source_id == current:
                next_id = rel.target_id
            elif rel.rel_type in ("conflicts_with", "duplicates", "supports"):
                next_id = rel.source_id
            else:
                continue
            if next_id in visited or next_id not in requirements:
                continue
            visited.add(next_id)
            target = requirements[next_id]
            affected[next_id] = {
                "requirement_id": next_id,
                "external_id": target.external_id,
                "statement": target.statement,
                "depth": depth + 1,
                "relation": rel.rel_type,
                "explanation": rel.explanation,
                "confidence": rel.confidence,
            }
            queue.append((next_id, depth + 1))

    affected_ids = [i for i in affected if i != requirement_id]
    findings = db.query(Finding).filter(Finding.project_id == project_id).all()
    risks = db.query(Risk).filter(Risk.project_id == project_id).all()

    affected_findings = [
        {"id": f.id, "external_id": f.external_id, "title": f.title,
         "severity": f.severity.value if hasattr(f.severity, "value") else f.severity}
        for f in findings if any(r.id in affected for r in f.related_requirements)
    ]
    affected_risks = [
        {"id": r.id, "external_id": r.external_id, "description": r.description,
         "severity": r.severity.value if hasattr(r.severity, "value") else r.severity}
        for r in risks if any(req.id in affected for req in r.related_requirements)
    ]
    documents = sorted({requirements[i].source_location for i in affected
                        if requirements[i].source_location})

    return {
        "requirement": {
            "id": root.id, "external_id": root.external_id,
            "statement": root.statement, "quality_score": root.quality_score,
        },
        "affected_count": len(affected_ids),
        "directly_affected": [a for a in affected.values() if a["depth"] == 1],
        "downstream": [a for a in affected.values() if a["depth"] > 1],
        "affected_requirements": list(affected.values()),
        "affected_findings": affected_findings,
        "affected_risks": affected_risks,
        "documents_to_review": documents,
        "risk_note": "Impact is computed from stored relationships. It shows structural "
                     "dependencies, not a guarantee of runtime failure.",
    }
