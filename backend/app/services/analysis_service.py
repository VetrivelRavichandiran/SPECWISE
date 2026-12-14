"""SPECWISE analysis orchestration.

Pipeline:
  documents -> requirement extraction (rule-based + optional verified LLM)
  -> quality scoring -> relationship detection (conflict/dependency/duplicate)
  -> evidence-linked findings -> risks -> persisted snapshot.
"""
from datetime import datetime
from typing import Any, Dict, List

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.utils import to_enum
from app.models import (
    AnalysisSession, Requirement, Finding, Risk, RequirementRelationship,
    FindingType, Severity, RequirementCategory, RequirementPriority,
    RequirementStatus, Document, DocumentStatus,
    finding_related_requirements, risk_related_requirements,
)
from app.services.ai_service import ai_service
from app.services.quality_service import (
    score_requirement, build_quality_summary, _dominant_variants,
)
from app.services.relationship_service import (
    detect_relationships, compute_impact, context_tokens, similarity,
    _dependency_object,
)
from app.services.requirement_service import extract_requirements_from_document
from app.services.text_utils import normalize_ws, page_for_quote


def _severity_from_score(likelihood: int, impact: int) -> str:
    score = likelihood * impact
    if score >= 16:
        return "critical"
    if score >= 10:
        return "high"
    if score >= 5:
        return "medium"
    return "low"


def _severity_enum(value: str) -> Severity:
    return to_enum(Severity, value, Severity.MEDIUM)


def _quality_severity(score: float) -> str:
    if score < 40:
        return "high"
    if score < 60:
        return "medium"
    return "low"


def _priority_for_severity(severity: str) -> str:
    return {"critical": "p1", "high": "p2", "medium": "p3", "low": "p4"}.get(severity, "p3")


def _delete_previous_analysis(db: Session, project_id: int) -> None:
    """Remove the previous generated analysis while keeping sessions as history."""
    old_req_ids = [r[0] for r in db.query(Requirement.id).filter(
        Requirement.project_id == project_id).all()]
    old_finding_ids = [r[0] for r in db.query(Finding.id).filter(
        Finding.project_id == project_id).all()]
    old_risk_ids = [r[0] for r in db.query(Risk.id).filter(
        Risk.project_id == project_id).all()]

    if old_req_ids or old_finding_ids:
        db.execute(finding_related_requirements.delete().where(or_(
            finding_related_requirements.c.requirement_id.in_(old_req_ids),
            finding_related_requirements.c.finding_id.in_(old_finding_ids),
        )))
    if old_req_ids or old_risk_ids:
        db.execute(risk_related_requirements.delete().where(or_(
            risk_related_requirements.c.requirement_id.in_(old_req_ids),
            risk_related_requirements.c.risk_id.in_(old_risk_ids),
        )))
    db.query(RequirementRelationship).filter(
        RequirementRelationship.project_id == project_id).delete(synchronize_session=False)
    db.query(Finding).filter(Finding.project_id == project_id).delete(synchronize_session=False)
    db.query(Risk).filter(Risk.project_id == project_id).delete(synchronize_session=False)
    db.query(Requirement).filter(Requirement.project_id == project_id).delete(synchronize_session=False)
    db.commit()


def _verification(candidate: dict, text: str) -> dict:
    """Verify an LLM-provided quote against the document. Never invent a page."""
    quote = candidate.get("evidence")
    page, found = page_for_quote(text, quote) if quote else (None, False)
    if not found:
        candidate["evidence"] = None
        candidate["page_number"] = None
        candidate["confidence"] = 0.45
        candidate["analysis_method"] = "llm-unverified"
        candidate["verification"] = "Quote not found in the document; evidence marked unavailable."
    else:
        candidate["evidence"] = normalize_ws(quote)
        candidate["page_number"] = page
        candidate["confidence"] = round(0.88 if page else 0.82, 2)
        candidate["verification"] = "Quote verified against the source document."
    return candidate


async def _collect_candidates(docs: List[Document]) -> List[dict]:
    candidates: List[dict] = []
    for doc in docs:
        text = doc.extracted_text or ""
        rule_items = extract_requirements_from_document(
            text, doc.original_filename, doc.id)
        seen = set()
        for item in rule_items:
            key = normalize_ws(item["statement"]).lower()
            if key in seen:
                continue
            seen.add(key)
            candidates.append(item)

        if ai_service.enabled:
            ai_items = await ai_service.extract_requirements_from_text(
                text, doc.original_filename)
            for item in ai_items:
                key = normalize_ws(item["statement"]).lower()
                if key in seen:
                    continue
                seen.add(key)
                item = _verification(item, text)
                item["document_id"] = doc.id
                item["document_name"] = doc.original_filename
                candidates.append(item)
    return candidates


async def run_full_analysis(db: Session, project_id: int) -> AnalysisSession:
    session = AnalysisSession(
        project_id=project_id, status="running", started_at=datetime.now())
    db.add(session)
    db.commit()
    db.refresh(session)

    try:
        docs = db.query(Document).filter(
            Document.project_id == project_id,
            Document.status == DocumentStatus.PROCESSED,
        ).all()
        if not docs:
            session.status = "failed"
            session.error_message = "No processed documents available for analysis"
            session.completed_at = datetime.now()
            db.commit()
            return session

        _delete_previous_analysis(db, project_id)

        candidates = await _collect_candidates(docs)
        if not candidates:
            session.status = "failed"
            session.error_message = "No requirements could be extracted from the processed documents"
            session.completed_at = datetime.now()
            db.commit()
            return session

        statements = [c["statement"] for c in candidates]
        dominant = _dominant_variants(statements)

        requirements: List[Requirement] = []
        for index, item in enumerate(candidates, 1):
            quality = score_requirement(
                item["statement"], item["category"], item.get("evidence"),
                item.get("document_name"), item.get("page_number"),
                statements, dominant)
            req = Requirement(
                project_id=project_id,
                document_id=item.get("document_id"),
                session_id=session.id,
                external_id=f"REQ-P{project_id}-{index:03d}",
                statement=item["statement"],
                category=to_enum(RequirementCategory, item.get("category"),
                                 RequirementCategory.FUNCTIONAL),
                priority=to_enum(RequirementPriority, item.get("priority"),
                                 RequirementPriority.P3),
                requirement_type=item.get("type", "functional"),
                status=RequirementStatus.EXTRACTED,
                confidence=item.get("confidence", 0.6),
                source_page=(f"Page {item['page_number']}"
                             if item.get("page_number") is not None else None),
                page_number=item.get("page_number"),
                source_location=item.get("document_name"),
                evidence=item.get("evidence"),
                analysis_method=item.get("analysis_method", "rule"),
                quality_score=quality["quality_score"],
                clarity_score=quality["scores"]["clarity"],
                completeness_score=quality["scores"]["completeness"],
                testability_score=quality["scores"]["testability"],
                consistency_score=quality["scores"]["consistency"],
                traceability_score=quality["scores"]["traceability"],
                measurability_score=quality["scores"]["measurability"],
                quality_issues=quality["issues"],
            )
            db.add(req)
            requirements.append(req)
        db.flush()

        # --- Relationships ---
        detected = detect_relationships(requirements)
        rel_models = []
        for rel in detected:
            model = RequirementRelationship(
                project_id=project_id, session_id=session.id,
                source_id=rel["source_id"], target_id=rel["target_id"],
                rel_type=rel["rel_type"], confidence=rel["confidence"],
                explanation=rel["explanation"], evidence=rel["evidence"],
                status="detected", analysis_method="rule")
            db.add(model)
            rel_models.append(model)
        db.flush()

        req_by_id = {r.id: r for r in requirements}

        # --- Findings: requirement quality (evidence-linked) ---
        findings = []
        amb_count = 0
        mis_count = 0

        def add_finding(finding_type, subtype, external_prefix, title, description,
                        severity, evidence, related, suggestion=None,
                        consequences=None, resolution=None, confidence=0.7,
                        priority=None):
            nonlocal amb_count, mis_count
            if finding_type == FindingType.AMBIGUITY:
                amb_count += 1
                external = f"{external_prefix}-P{project_id}-{amb_count:03d}"
            else:
                mis_count += 1
                external = f"{external_prefix}-P{project_id}-{mis_count:03d}"
            finding = Finding(
                project_id=project_id, session_id=session.id,
                finding_type=finding_type, subtype=subtype,
                external_id=external, title=title[:500],
                description=description,
                severity=_severity_enum(severity),
                priority=priority or _priority_for_severity(severity),
                confidence=confidence, analysis_method="rule",
                suggested_clarification=suggestion,
                potential_consequences=consequences,
                recommended_resolution=resolution,
                evidence=evidence, status="open", resolved=False,
            )
            finding.related_requirements = [req_by_id[i] for i in related if i in req_by_id]
            db.add(finding)
            findings.append(finding)
            return finding

        vague_count = 0
        for req in requirements:
            issues = req.quality_issues or []
            vague = [i for i in issues if i["dimension"] == "clarity"]
            testability = [i for i in issues if i["dimension"] in ("testability", "measurability")]
            completeness = [i for i in issues if i["dimension"] == "completeness"]
            severity = _quality_severity(req.quality_score)
            evidence = {
                "source_document": req.source_location,
                "page": req.page_number,
                "quote": req.evidence,
                "requirement_external_id": req.external_id,
            }
            if vague:
                primary = vague[0]
                add_finding(
                    FindingType.AMBIGUITY, "ambiguous_language", "AMB",
                    f"Ambiguous language in {req.external_id}",
                    f'{primary["issue"]}. Requirement: "{req.statement}"',
                    severity, evidence, [req.id], primary["suggestion"],
                    "Different teams may implement different behaviour and fail acceptance review.",
                    confidence=0.85)
                vague_count += 1
            elif testability:
                primary = testability[0]
                add_finding(
                    FindingType.AMBIGUITY, "non_testable", "AMB",
                    f"Requirement {req.external_id} cannot be verified objectively",
                    f'{primary["issue"]}. Requirement: "{req.statement}"',
                    severity, evidence, [req.id], primary["suggestion"],
                    "The requirement cannot be accepted or rejected by a test.",
                    confidence=0.8)
            elif completeness:
                primary = completeness[0]
                add_finding(
                    FindingType.MISSING, "incomplete_requirement", "MIS",
                    f"Incomplete requirement {req.external_id}",
                    f'{primary["issue"]}. Requirement: "{req.statement}"',
                    severity, evidence, [req.id], primary["suggestion"],
                    "Missing detail can cause rework during implementation.",
                    confidence=0.75)

        # --- Findings: conflicts, duplicates, terminology ---
        con_count = 0
        conflict_rels = []
        duplicate_count = 0
        terminology_count = 0
        for rel in rel_models:
            if rel.rel_type not in ("conflicts_with", "duplicates"):
                continue
            source = req_by_id.get(rel.source_id)
            target = req_by_id.get(rel.target_id)
            if not source or not target:
                continue
            is_duplicate = rel.rel_type == "duplicates"
            is_terminology = (rel.explanation or "").startswith("Inconsistent terminology")
            if is_duplicate:
                duplicate_count += 1
            elif is_terminology:
                terminology_count += 1
            else:
                conflict_rels.append(rel)
            con_count += 1
            severity = "medium" if is_terminology else "high"
            if is_duplicate:
                severity = "medium"
            if rel.confidence >= 0.9 and not is_duplicate and not is_terminology:
                severity = "critical"
            evidence = {
                "source_document": source.source_location,
                "page": source.page_number,
                "quote": source.evidence,
                "source_requirement": source.external_id,
                "target_requirement": target.external_id,
                "target_quote": target.evidence,
                "target_document": target.source_location,
                "target_page": target.page_number,
            }
            subtype = ("duplicates" if is_duplicate else
                       "inconsistent_terminology" if is_terminology else
                       "numerical_conflict" if any(ch.isdigit() for ch in rel.explanation or "") else
                       "conflicting_behaviour")
            add_finding(
                FindingType.CONTRADICTION, subtype, "CON",
                f"{source.external_id} and {target.external_id} "
                f"{'are duplicates' if is_duplicate else 'may conflict'}",
                f"{rel.explanation} Source: \"{source.statement}\". "
                f"Target: \"{target.statement}\".",
                severity, evidence, [source.id, target.id],
                "Review both requirements with the stakeholders and keep one clear, "
                "non-conflicting obligation.",
                "Implementation may satisfy one requirement and violate the other.",
                "Resolve the conflict and update the source specification.",
                confidence=rel.confidence,
                priority="p1" if severity == "critical" else _priority_for_severity(severity))

        # --- Findings: coverage gaps (project-level) ---
        corpus = " ".join(r.statement.lower() for r in requirements)
        coverage_areas = {
            "security": ("authenticat", "authoriz", "encrypt", "access control", "password"),
            "error handling": ("error", "exception", "failure", "fault"),
            "performance": ("performance", "response time", "latency", "throughput"),
            "data protection": ("encrypt", "privacy", "data protection", "retention"),
            "usability": ("usability", "accessib", "user-friendly"),
            "reliability": ("availability", "backup", "recover", "uptime"),
        }
        missing_areas = []
        if len(requirements) >= 3:
            for area, keywords in coverage_areas.items():
                if not any(keyword in corpus for keyword in keywords):
                    missing_areas.append(area)
                    add_finding(
                        FindingType.MISSING, "missing_area", "MIS",
                        f"No requirement covers {area}",
                        f"Across {len(requirements)} requirement(s) in {len(docs)} document(s), "
                        f"no requirement mentions {area}. This is a coverage gap, not a "
                        f"statement that {area} is unimportant.",
                        "high" if area in ("security", "data protection") else "medium",
                        {"source_document": None, "page": None, "quote": None,
                         "scope": "project-wide"},
                        [], f"Add an explicit {area} requirement with measurable criteria.",
                        f"An implementation could omit {area} without violating any stated requirement.",
                        confidence=0.7)

        # --- Findings: dependency gaps ---
        for req in requirements:
            obj, phrase = _dependency_object(req.statement)
            if not obj:
                continue
            obj_tokens = context_tokens(obj)
            if not obj_tokens:
                continue
            covered = any(
                other.id != req.id and similarity(obj_tokens, context_tokens(other.statement)) >= 0.5
                for other in requirements)
            if not covered:
                add_finding(
                    FindingType.MISSING, "missing_dependency", "MIS",
                    f"{req.external_id} depends on an undefined requirement",
                    f'The requirement states that it "{phrase} {obj}", but no other '
                    f"requirement defines that dependency.",
                    "medium",
                    {"source_document": req.source_location, "page": req.page_number,
                     "quote": req.evidence, "requirement_external_id": req.external_id},
                    [req.id],
                    f"Add an explicit requirement for: {obj}.",
                    "The dependency cannot be planned or verified.",
                    confidence=0.7)

        session.requirements_extracted = len(requirements)
        session.ambiguities_found = amb_count
        session.contradictions_found = con_count
        session.missing_found = mis_count
        session.conflicts_found = len(conflict_rels)
        session.duplicates_found = duplicate_count
        session.dependencies_found = len([r for r in rel_models if r.rel_type == "depends_on"])

        # --- Risks ---
        risks_data = []

        for rel in conflict_rels:
            source = req_by_id.get(rel.source_id)
            target = req_by_id.get(rel.target_id)
            if not source or not target:
                continue
            likelihood = 4
            impact = 5 if rel.confidence >= 0.9 else 4
            severity = _severity_from_score(likelihood, impact)
            risks_data.append({
                "description": f"Unresolved conflict between {source.external_id} and "
                               f"{target.external_id}: {rel.explanation}",
                "category": "requirement consistency",
                "likelihood": likelihood, "impact": impact, "severity": severity,
                "mitigation": "Resolve the conflict with stakeholders before implementation.",
                "related": [source.id, target.id],
                "evidence": rel.evidence,
            })

        low_quality = [r for r in requirements if (r.quality_score or 0) < 60]
        if low_quality:
            avg = round(sum(r.quality_score or 0 for r in low_quality) / len(low_quality), 1)
            risks_data.append({
                "description": f"{len(low_quality)} requirement(s) score below 60/100 in quality "
                               f"(average {avg}). Weak requirements raise rework risk.",
                "category": "requirement quality",
                "likelihood": 4,
                "impact": 4 if len(low_quality) > 3 else 3,
                "severity": _severity_from_score(4, 4 if len(low_quality) > 3 else 3),
                "mitigation": "Rewrite the lowest scoring requirements with measurable criteria.",
                "related": [r.id for r in sorted(low_quality, key=lambda r: r.quality_score or 0)[:5]],
                "evidence": {"scope": "project-wide", "requirement_count": len(low_quality)},
            })

        if missing_areas:
            risks_data.append({
                "description": "Coverage gaps detected for: " + ", ".join(missing_areas) + ".",
                "category": "completeness",
                "likelihood": 4, "impact": 4,
                "severity": _severity_from_score(4, 4),
                "mitigation": "Add explicit requirements for the uncovered areas.",
                "related": [],
                "evidence": {"scope": "project-wide", "areas": missing_areas},
            })

        if duplicate_count:
            risks_data.append({
                "description": f"{duplicate_count} duplicate or overlapping requirement "
                               f"relationship(s) detected; effort may be double-counted.",
                "category": "requirement duplication",
                "likelihood": 3, "impact": 3,
                "severity": _severity_from_score(3, 3),
                "mitigation": "Consolidate duplicates so each obligation is defined once.",
                "related": [], "evidence": {"scope": "project-wide"},
            })

        # Dependency concentration risk
        out_degree = {}
        for rel in rel_models:
            if rel.rel_type in ("depends_on", "impacts"):
                out_degree[rel.source_id] = out_degree.get(rel.source_id, 0) + 1
        if out_degree:
            top_id, top_count = max(out_degree.items(), key=lambda kv: kv[1])
            if top_count >= 2 and top_id in req_by_id:
                hub = req_by_id[top_id]
                risks_data.append({
                    "description": f"{hub.external_id} has {top_count} downstream dependencies; "
                                   f"a change to it can impact several requirements.",
                    "category": "dependency",
                    "likelihood": 3,
                    "impact": min(5, 2 + top_count),
                    "severity": _severity_from_score(3, min(5, 2 + top_count)),
                    "mitigation": "Review the impact before changing this requirement and add tests.",
                    "related": [hub.id],
                    "evidence": {"source_document": hub.source_location,
                                 "page": hub.page_number, "quote": hub.evidence},
                })

        risk_models = []
        for index, item in enumerate(risks_data, 1):
            risk = Risk(
                project_id=project_id, session_id=session.id,
                external_id=f"RSK-P{project_id}-{index:03d}",
                description=item["description"], category=item["category"],
                likelihood=item["likelihood"], impact=item["impact"],
                severity=_severity_enum(item["severity"]),
                mitigation=item["mitigation"], evidence=item.get("evidence"),
                priority=_priority_for_severity(item["severity"]),
                resolution_status="open",
            )
            risk.related_requirements = [req_by_id[i] for i in item["related"]
                                         if i in req_by_id]
            db.add(risk)
            risk_models.append(risk)

        session.risks_identified = len(risk_models)
        session.avg_quality_score = round(
            sum(r.quality_score or 0 for r in requirements) / len(requirements), 1)
        session.analysis_method = ("llm+rule"
                                   if any(r.analysis_method.startswith("llm") for r in requirements)
                                   else "rule")
        session.snapshot = _snapshot(requirements, findings, risk_models, rel_models)
        session.status = "completed"
        session.completed_at = datetime.now()
        db.commit()
        db.refresh(session)
        return session

    except Exception as exc:  # keep the session row for diagnostics
        db.rollback()
        session = db.query(AnalysisSession).filter(
            AnalysisSession.id == session.id).first()
        session.status = "failed"
        session.error_message = str(exc)
        session.completed_at = datetime.now()
        db.commit()
        return session


def _snapshot(requirements, findings, risks, relationships) -> dict:
    return {
        "requirements": [
            {"external_id": r.external_id, "statement": r.statement,
             "category": r.category.value if hasattr(r.category, "value") else r.category,
             "priority": r.priority.value if hasattr(r.priority, "value") else r.priority,
             "quality_score": r.quality_score,
             "page_number": r.page_number,
             "document": r.source_location}
            for r in requirements
        ],
        "findings": [
            {"external_id": f.external_id,
             "type": f.finding_type.value if hasattr(f.finding_type, "value") else f.finding_type,
             "subtype": f.subtype, "title": f.title,
             "severity": f.severity.value if hasattr(f.severity, "value") else f.severity}
            for f in findings
        ],
        "risks": [
            {"external_id": r.external_id,
             "severity": r.severity.value if hasattr(r.severity, "value") else r.severity,
             "description": r.description, "likelihood": r.likelihood, "impact": r.impact}
            for r in risks
        ],
        "relationship_count": len(relationships),
        "counts": {
            "requirements": len(requirements), "findings": len(findings),
            "risks": len(risks), "relationships": len(relationships),
        },
    }


def build_evidence_graph(db: Session, project_id: int) -> Dict[str, Any]:
    """Build the graph from stored requirements, findings, risks and relationships."""
    nodes = []
    edges = []

    docs = db.query(Document).filter(
        Document.project_id == project_id,
        Document.status == DocumentStatus.PROCESSED).all()
    for doc in docs:
        nodes.append({
            "id": f"doc-{doc.id}", "type": "document",
            "label": doc.original_filename,
            "data": {"filename": doc.original_filename, "pages": doc.page_count,
                     "file_type": doc.file_type},
        })

    reqs = db.query(Requirement).filter(Requirement.project_id == project_id).all()
    req_ids = {r.id for r in reqs}
    for req in reqs:
        nodes.append({
            "id": f"req-{req.id}", "type": "requirement",
            "label": f"{req.external_id}: {req.statement[:60]}",
            "data": {
                "external_id": req.external_id,
                "category": req.category.value if hasattr(req.category, "value") else req.category,
                "priority": req.priority.value if hasattr(req.priority, "value") else req.priority,
                "statement": req.statement, "confidence": req.confidence,
                "quality_score": req.quality_score,
                "source_document": req.source_location,
                "page": req.page_number,
                "evidence": req.evidence,
            },
        })
        if req.document_id:
            edges.append({"id": f"e-doc-{req.id}", "source": f"doc-{req.document_id}",
                          "target": f"req-{req.id}", "type": "derived_from",
                          "label": "derived from"})

    for rel in db.query(RequirementRelationship).filter(
            RequirementRelationship.project_id == project_id).all():
        if rel.source_id not in req_ids or rel.target_id not in req_ids:
            continue
        edges.append({
            "id": f"rel-{rel.id}", "source": f"req-{rel.source_id}",
            "target": f"req-{rel.target_id}", "type": rel.rel_type,
            "label": rel.rel_type.replace("_", " "), "confidence": rel.confidence,
            "evidence": {"explanation": rel.explanation,
                         "status": rel.status, **(rel.evidence or {})},
        })

    findings = db.query(Finding).filter(Finding.project_id == project_id).all()
    for f in findings:
        nodes.append({
            "id": f"finding-{f.id}",
            "type": f.finding_type.value if hasattr(f.finding_type, "value") else f.finding_type,
            "label": f"{f.external_id}: {f.title[:55]}",
            "data": {"external_id": f.external_id,
                     "severity": f.severity.value if hasattr(f.severity, "value") else f.severity,
                     "description": f.description, "subtype": f.subtype,
                     "status": f.status, "page": (f.evidence or {}).get("page"),
                     "source_document": (f.evidence or {}).get("source_document")},
        })
        for req in f.related_requirements:
            edges.append({"id": f"e-f-{f.id}-r-{req.id}",
                          "source": f"finding-{f.id}", "target": f"req-{req.id}",
                          "type": "indicates", "label": "indicates"})

    risks = db.query(Risk).filter(Risk.project_id == project_id).all()
    for r in risks:
        nodes.append({
            "id": f"risk-{r.id}", "type": "risk",
            "label": f"{r.external_id}: {r.description[:55]}",
            "data": {"external_id": r.external_id,
                     "severity": r.severity.value if hasattr(r.severity, "value") else r.severity,
                     "likelihood": r.likelihood, "impact": r.impact,
                     "category": r.category, "status": r.resolution_status},
        })
        for req in r.related_requirements:
            edges.append({"id": f"e-r-{r.id}-req-{req.id}",
                          "source": f"risk-{r.id}", "target": f"req-{req.id}",
                          "type": "causes", "label": "causes"})

    return {"nodes": nodes, "edges": edges}


def generate_report_data(db: Session, project_id: int) -> Dict[str, Any]:
    from app.models import Project, Report

    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        return {}

    docs = db.query(Document).filter(
        Document.project_id == project_id,
        Document.status == DocumentStatus.PROCESSED).all()
    reqs = db.query(Requirement).filter(
        Requirement.project_id == project_id).order_by(Requirement.external_id).all()
    findings = db.query(Finding).filter(Finding.project_id == project_id).all()
    risks = db.query(Risk).filter(Risk.project_id == project_id).all()
    relationships = db.query(RequirementRelationship).filter(
        RequirementRelationship.project_id == project_id).all()
    latest = db.query(AnalysisSession).filter(
        AnalysisSession.project_id == project_id,
        AnalysisSession.status == "completed",
    ).order_by(AnalysisSession.completed_at.desc()).first()

    quality = build_quality_summary(reqs)

    def finding_dict(f):
        return {
            "id": f.external_id, "title": f.title, "description": f.description,
            "severity": f.severity.value if hasattr(f.severity, "value") else f.severity,
            "subtype": f.subtype, "status": f.status,
            "suggestion": f.suggested_clarification,
            "consequences": f.potential_consequences,
            "resolution": f.recommended_resolution,
            "evidence": f.evidence,
            "requirement_ids": [r.external_id for r in f.related_requirements],
        }

    ambiguity = [finding_dict(f) for f in findings
                 if f.finding_type == FindingType.AMBIGUITY]
    contradictions = [finding_dict(f) for f in findings
                      if f.finding_type == FindingType.CONTRADICTION]
    missing = [finding_dict(f) for f in findings
               if f.finding_type == FindingType.MISSING]
    outstanding = [finding_dict(f) for f in findings
                   if (f.status or "open") in ("open", "under_review")]

    req_by_id = {r.id: r for r in reqs}
    dependency_rows = []
    for rel in relationships:
        source = req_by_id.get(rel.source_id)
        target = req_by_id.get(rel.target_id)
        if not source or not target:
            continue
        dependency_rows.append({
            "id": f"REL-{rel.id}", "type": rel.rel_type.replace("_", " "),
            "confidence": rel.confidence, "status": rel.status,
            "source": source.external_id, "source_statement": source.statement,
            "target": target.external_id, "target_statement": target.statement,
            "explanation": rel.explanation,
        })

    traceability = [
        {"requirement": r.external_id, "document": r.source_location,
         "page": r.page_number, "quote": r.evidence,
         "status": "linked" if (r.evidence and r.source_location) else "partial"}
        for r in reqs
    ]

    recommendations = []
    for f in findings:
        if f.status in ("resolved", "dismissed"):
            continue
        recommendations.append({
            "finding": f.external_id,
            "priority": f.priority,
            "problem": f.title,
            "why": f.potential_consequences or "The issue can cause ambiguity or rework.",
            "evidence": f.evidence,
            "recommendation": f.suggested_clarification or f.recommended_resolution,
            "expected_improvement": "Clearer, testable requirement text and fewer review cycles.",
        })

    return {
        "project": {
            "name": project.name, "description": project.description,
            "created_at": project.created_at.isoformat() if project.created_at else None,
            "project_id": project.id,
        },
        "documents": [
            {"filename": d.original_filename, "pages": d.page_count,
             "type": d.file_type, "size": d.file_size,
             "uploaded": d.created_at.isoformat() if d.created_at else None,
             "status": d.status.value if hasattr(d.status, "value") else d.status}
            for d in docs
        ],
        "requirements": [
            {"id": r.external_id, "statement": r.statement,
             "category": r.category.value if hasattr(r.category, "value") else r.category,
             "priority": r.priority.value if hasattr(r.priority, "value") else r.priority,
             "type": r.requirement_type, "confidence": r.confidence,
             "quality_score": r.quality_score, "page": r.page_number,
             "document": r.source_location, "evidence": r.evidence}
            for r in reqs
        ],
        "quality": quality,
        "ambiguities": ambiguity,
        "contradictions": contradictions,
        "missing": missing,
        "dependencies": dependency_rows,
        "traceability": traceability,
        "recommendations": recommendations,
        "outstanding": outstanding,
        "risks": [
            {"id": r.external_id, "description": r.description,
             "category": r.category, "likelihood": r.likelihood, "impact": r.impact,
             "severity": r.severity.value if hasattr(r.severity, "value") else r.severity,
             "mitigation": r.mitigation, "status": r.resolution_status,
             "requirement_ids": [q.external_id for q in r.related_requirements]}
            for r in risks
        ],
        "analysis": {
            "method": latest.analysis_method if latest else "rule",
            "completed_at": latest.completed_at.isoformat() if latest and latest.completed_at else None,
            "session_id": latest.id if latest else None,
        },
        "limitations": [
            "Requirement quality scores are calculated heuristics, not an external standard "
            "or an expert assessment.",
            "Conflict detection compares text patterns and numeric constraints. It cannot "
            "understand every domain-specific exception.",
            "Page numbers are shown only when the source format exposes them. DOCX and TXT "
            "files do not provide reliable page numbers.",
            "Relationships are detected automatically and can be accepted or rejected by users.",
            "The analysis reflects the documents that are currently uploaded and processed.",
        ],
        "summary": {
            "total_documents": len(docs),
            "total_requirements": len(reqs),
            "total_ambiguities": len(ambiguity),
            "total_contradictions": len(contradictions),
            "total_missing": len(missing),
            "total_risks": len(risks),
            "total_relationships": len(relationships),
            "resolved_findings": len([f for f in findings if f.status == "resolved"]),
            "avg_quality_score": quality["project_score"],
        },
    }


def compare_analysis(db: Session, project_id: int,
                     from_session_id: int | None = None,
                     to_session_id: int | None = None) -> dict:
    sessions = db.query(AnalysisSession).filter(
        AnalysisSession.project_id == project_id,
        AnalysisSession.status == "completed",
    ).order_by(AnalysisSession.completed_at.asc()).all()

    if len(sessions) < 2:
        latest = sessions[-1] if sessions else None
        latest_snapshot = (latest.snapshot or {}) if latest else {}
        latest_reqs = latest_snapshot.get("requirements", [])
        latest_score = (round(sum(r.get("quality_score") or 0 for r in latest_reqs)
                              / len(latest_reqs), 1) if latest_reqs else 0)
        return {
            "from_session": None,
            "to_session": ({
                "id": latest.id,
                "completed_at": latest.completed_at.isoformat()
                if latest.completed_at else None,
                "quality_score": latest_score,
            } if latest else None),
            "newly_identified": [], "modified": [], "removed": [],
            "resolved_issues": [], "new_issues": [], "new_conflicts": [],
            "quality_change": {"from": latest_score, "to": latest_score, "delta": 0},
            "risk_changes": [],
            "message": "Run the analysis at least twice to compare results.",
        }

    by_id = {s.id: s for s in sessions}
    from_session = by_id.get(from_session_id) if from_session_id else sessions[-2]
    to_session = by_id.get(to_session_id) if to_session_id else sessions[-1]
    if not from_session or not to_session:
        from_session, to_session = sessions[-2], sessions[-1]

    old = from_session.snapshot or {}
    new = to_session.snapshot or {}
    old_reqs = {r["external_id"]: r for r in old.get("requirements", [])}
    new_reqs = {r["external_id"]: r for r in new.get("requirements", [])}
    # Findings and risks are matched by content, because IDs are regenerated
    # on every analysis run.
    def finding_key(f):
        return f"{(f.get('type') or '')}|{(f.get('subtype') or '')}|{(f.get('title') or '')[:100]}"

    def risk_key(r):
        return (r.get("description") or "")[:100]

    old_findings = {finding_key(f): f for f in old.get("findings", [])}
    new_findings = {finding_key(f): f for f in new.get("findings", [])}
    old_risks = {risk_key(r): r for r in old.get("risks", [])}
    new_risks = {risk_key(r): r for r in new.get("risks", [])}

    # Requirements are matched by statement similarity because IDs are
    # regenerated on every run.
    def find_match(statement, pool):
        target_tokens = context_tokens(statement)
        best, best_score = None, 0.0
        for ext, item in pool.items():
            score = similarity(target_tokens, context_tokens(item.get("statement", "")))
            if score > best_score:
                best, best_score = item, score
        return best, best_score

    new_items, modified, removed = [], [], []
    matched_old = set()
    for ext, item in new_reqs.items():
        match, score = find_match(item["statement"], old_reqs)
        if match and score >= 0.75:
            matched_old.add(match["external_id"])
            if (match.get("statement") != item.get("statement") or
                    match.get("quality_score") != item.get("quality_score")):
                modified.append({
                    "statement": item["statement"],
                    "previous_statement": match.get("statement"),
                    "quality_from": match.get("quality_score"),
                    "quality_to": item.get("quality_score"),
                    "similarity": round(score, 2),
                })
        else:
            new_items.append(item)
    for ext, item in old_reqs.items():
        if ext not in matched_old:
            _, score = find_match(item["statement"], new_reqs)
            if score < 0.75:
                removed.append(item)

    resolved = [f for key, f in old_findings.items() if key not in new_findings]
    new_issues = [f for key, f in new_findings.items() if key not in old_findings]
    new_conflicts = [f for f in new_issues if f.get("type") == "contradiction"]
    risk_changes = []
    for ext, risk in new_risks.items():
        previous = old_risks.get(ext)
        if not previous or previous.get("severity") != risk.get("severity"):
            risk_changes.append({"risk": risk,
                                 "previous_severity": previous.get("severity")
                                 if previous else None})

    def quality_of(snapshot):
        reqs = snapshot.get("requirements", [])
        return round(sum(r.get("quality_score") or 0 for r in reqs) / len(reqs), 1) if reqs else 0

    q_from, q_to = quality_of(old), quality_of(new)
    return {
        "from_session": {"id": from_session.id,
                         "completed_at": from_session.completed_at.isoformat()
                         if from_session.completed_at else None,
                         "quality_score": q_from},
        "to_session": {"id": to_session.id,
                       "completed_at": to_session.completed_at.isoformat()
                       if to_session.completed_at else None,
                       "quality_score": q_to},
        "newly_identified": new_items,
        "modified": modified,
        "removed": removed,
        "resolved_issues": resolved,
        "new_issues": new_issues,
        "new_conflicts": new_conflicts,
        "quality_change": {"from": q_from, "to": q_to, "delta": round(q_to - q_from, 1)},
        "risk_changes": risk_changes,
        "message": None,
    }
