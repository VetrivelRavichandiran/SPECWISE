"""SPECWISE Analysis Orchestration Service"""
import uuid
from datetime import datetime
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models import (
    AnalysisSession, Requirement, Finding, Risk,
    FindingType, Severity, RequirementStatus
)
from app.services.ai_service import ai_service
from app.services.document_service import get_document_path
import os


def _generate_external_id(prefix: str, project_id: int, index: int) -> str:
    """Generate globally unique external IDs including project ID"""
    return f"{prefix}-P{project_id}-{index:03d}"


def _severity_from_score(likelihood: int, impact: int) -> str:
    score = likelihood * impact
    if score >= 16:
        return "critical"
    elif score >= 10:
        return "high"
    elif score >= 5:
        return "medium"
    return "low"


async def run_full_analysis(db: Session, project_id: int) -> AnalysisSession:
    """Run complete analysis pipeline for a project"""
    session = AnalysisSession(
        project_id=project_id,
        status="running",
        started_at=datetime.now()
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    try:
        # Get all processed documents
        from app.models import Document, DocumentStatus, Project
        docs = db.query(Document).filter(
            Document.project_id == project_id,
            Document.status == DocumentStatus.PROCESSED
        ).all()

        if not docs:
            session.status = "failed"
            session.error_message = "No processed documents available for analysis"
            db.commit()
            return session

        # Combine text from all documents
        all_text = ""
        doc_map = {}
        for doc in docs:
            doc_map[doc.id] = doc.filename
            all_text += f"\n\n=== {doc.filename} ===\n{doc.extracted_text or ''}"

        # Extract requirements
        raw_reqs = await ai_service.extract_requirements(all_text, "Project Documents")
        
        # Deduplicate by statement similarity
        seen = set()
        unique_reqs = []
        for r in raw_reqs:
            key = r["statement"].lower()[:50]
            if key not in seen:
                seen.add(key)
                unique_reqs.append(r)

        # Save requirements
        for i, r in enumerate(unique_reqs, 1):
            req = Requirement(
                project_id=project_id,
                external_id=_generate_external_id("REQ", project_id, i),
                statement=r["statement"],
                category=r.get("category", "functional"),
                priority=r.get("priority", "p3"),
                requirement_type=r.get("type", "shall"),
                evidence=r.get("evidence", ""),
                confidence=0.85
            )
            if r.get("evidence"):
                for doc in docs:
                    if (doc.extracted_text or "") and r["evidence"][:30] in (doc.extracted_text or ""):
                        req.document_id = doc.id
                        req.source_location = doc.filename
                        break
            db.add(req)
        db.commit()

        # Refresh requirements for analysis
        requirements = db.query(Requirement).filter(
            Requirement.project_id == project_id
        ).all()
        req_dicts = [
            {"statement": r.statement, "category": r.category, "external_id": r.external_id}
            for r in requirements
        ]

        session.requirements_extracted = len(requirements)

        # Detect ambiguities
        ambiguities = await ai_service.detect_ambiguities(req_dicts)
        for i, amb in enumerate(ambiguities, 1):
            finding = Finding(
                project_id=project_id,
                session_id=session.id,
                external_id=_generate_external_id("AMB", project_id, i),
                finding_type=FindingType.AMBIGUITY,
                title=f"Ambiguous: {amb['requirement_statement'][:60]}...",
                description=amb["reason"],
                severity=Severity.MEDIUM,
                suggested_clarification=amb.get("suggestion", ""),
                potential_consequences=amb.get("consequence", ""),
                evidence={"type": "language_pattern"}
            )
            db.add(finding)
        session.ambiguities_found = len(ambiguities)

        # Detect contradictions
        contradictions = await ai_service.detect_contradictions(req_dicts)
        for i, con in enumerate(contradictions, 1):
            finding = Finding(
                project_id=project_id,
                session_id=session.id,
                external_id=_generate_external_id("CON", project_id, i),
                finding_type=FindingType.CONTRADICTION,
                title=f"Conflict: {con['requirement_a'][:40]} vs {con['requirement_b'][:40]}",
                description=con["conflict"],
                severity=Severity.HIGH,
                recommended_resolution=con.get("resolution", "Review and clarify both requirements"),
                evidence={"requirement_a": con["requirement_a"], "requirement_b": con["requirement_b"]}
            )
            db.add(finding)
        session.contradictions_found = len(contradictions)

        # Detect missing requirements
        missing = await ai_service.detect_missing(req_dicts)
        for i, mis in enumerate(missing, 1):
            finding = Finding(
                project_id=project_id,
                session_id=session.id,
                external_id=_generate_external_id("MIS", project_id, i),
                finding_type=FindingType.MISSING,
                title=f"Missing: {mis['area']}",
                description=mis["why"],
                severity=Severity.MEDIUM,
                suggested_clarification=mis.get("suggestion", ""),
                potential_consequences=mis.get("impact", "May lead to gaps in implementation"),
                evidence={"area": mis["area"]}
            )
            db.add(finding)
        session.missing_found = len(missing)

        # Assess risks
        risks_data = await ai_service.assess_risks(
            req_dicts, ambiguities, contradictions, missing
        )
        for i, r in enumerate(risks_data, 1):
            risk = Risk(
                project_id=project_id,
                session_id=session.id,
                external_id=_generate_external_id("RSK", project_id, i),
                description=r["description"],
                category=r.get("category", "general"),
                likelihood=r.get("likelihood", 3),
                impact=r.get("impact", 3),
                severity=r.get("severity", _severity_from_score(
                    r.get("likelihood", 3), r.get("impact", 3)
                )),
                mitigation=r.get("mitigation", "Further analysis required")
            )
            db.add(risk)
        session.risks_identified = len(risks_data)

        session.status = "completed"
        session.completed_at = datetime.now()
        db.commit()
        return session

    except Exception as e:
        session.status = "failed"
        session.error_message = str(e)
        session.completed_at = datetime.now()
        db.commit()
        return session


def build_evidence_graph(db: Session, project_id: int) -> Dict[str, Any]:
    """Build the evidence relationship graph from actual data"""
    from app.models import Requirement, Finding, Risk, Document, DocumentStatus

    nodes = []
    edges = []

    # Document nodes
    docs = db.query(Document).filter(
        Document.project_id == project_id,
        Document.status == DocumentStatus.PROCESSED
    ).all()
    for doc in docs:
        nodes.append({
            "id": f"doc-{doc.id}",
            "type": "document",
            "label": doc.original_filename,
            "data": {"filename": doc.original_filename, "pages": doc.page_count}
        })

    # Requirement nodes
    reqs = db.query(Requirement).filter(
        Requirement.project_id == project_id
    ).all()
    for req in reqs:
        nodes.append({
            "id": f"req-{req.id}",
            "type": "requirement",
            "label": f"{req.external_id}: {req.statement[:50]}",
            "data": {
                "external_id": req.external_id,
                "category": req.category,
                "priority": req.priority,
                "statement": req.statement,
                "confidence": req.confidence
            }
        })
        # Link to source document
        if req.document_id:
            edges.append({
                "id": f"e-{req.id}-doc",
                "source": f"doc-{req.document_id}",
                "target": f"req-{req.id}",
                "type": "derived_from"
            })

    # Finding nodes
    findings = db.query(Finding).filter(
        Finding.project_id == project_id
    ).all()
    for f in findings:
        node_type = f.finding_type.value
        nodes.append({
            "id": f"finding-{f.id}",
            "type": node_type,
            "label": f"{f.external_id}: {f.title[:50]}",
            "data": {
                "external_id": f.external_id,
                "severity": f.severity,
                "description": f.description
            }
        })
        # Link findings to related requirements
        for req in f.related_requirements:
            edges.append({
                "id": f"e-{f.id}-req-{req.id}",
                "source": f"finding-{f.id}",
                "target": f"req-{req.id}",
                "type": "indicates"
            })

    # Risk nodes
    risks = db.query(Risk).filter(
        Risk.project_id == project_id
    ).all()
    for r in risks:
        nodes.append({
            "id": f"risk-{r.id}",
            "type": "risk",
            "label": f"{r.external_id}: {r.description[:50]}",
            "data": {
                "external_id": r.external_id,
                "severity": r.severity,
                "likelihood": r.likelihood,
                "impact": r.impact,
                "category": r.category
            }
        })
        # Link risks to requirements
        for req in r.related_requirements:
            edges.append({
                "id": f"e-{r.id}-req-{req.id}",
                "source": f"risk-{r.id}",
                "target": f"req-{req.id}",
                "type": "causes"
            })

    return {"nodes": nodes, "edges": edges}


def generate_report_data(db: Session, project_id: int) -> Dict[str, Any]:
    """Generate structured report data from actual analysis results"""
    from app.models import Project, Document, DocumentStatus, Requirement, Finding, Risk, FindingType

    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        return {}

    docs = db.query(Document).filter(
        Document.project_id == project_id,
        Document.status == DocumentStatus.PROCESSED
    ).all()
    reqs = db.query(Requirement).filter(Requirement.project_id == project_id).all()
    findings = db.query(Finding).filter(Finding.project_id == project_id).all()
    risks = db.query(Risk).filter(Risk.project_id == project_id).all()

    return {
        "project": {
            "name": project.name,
            "description": project.description,
            "created_at": project.created_at.isoformat() if project.created_at else None
        },
        "documents": [
            {"filename": d.original_filename, "pages": d.page_count, "type": d.file_type}
            for d in docs
        ],
        "requirements": [
            {
                "id": r.external_id,
                "statement": r.statement,
                "category": r.category,
                "priority": r.priority,
                "type": r.requirement_type,
                "confidence": r.confidence,
                "evidence": r.evidence
            }
            for r in reqs
        ],
        "ambiguities": [
            {
                "id": f.external_id,
                "title": f.title,
                "description": f.description,
                "severity": f.severity,
                "suggestion": f.suggested_clarification
            }
            for f in findings if f.finding_type == FindingType.AMBIGUITY
        ],
        "contradictions": [
            {
                "id": f.external_id,
                "title": f.title,
                "description": f.description,
                "severity": f.severity,
                "resolution": f.recommended_resolution
            }
            for f in findings if f.finding_type == FindingType.CONTRADICTION
        ],
        "missing": [
            {
                "id": f.external_id,
                "title": f.title,
                "description": f.description,
                "severity": f.severity,
                "suggestion": f.suggested_clarification
            }
            for f in findings if f.finding_type == FindingType.MISSING
        ],
        "risks": [
            {
                "id": r.external_id,
                "description": r.description,
                "category": r.category,
                "likelihood": r.likelihood,
                "impact": r.impact,
                "severity": r.severity,
                "mitigation": r.mitigation
            }
            for r in risks
        ],
        "summary": {
            "total_documents": len(docs),
            "total_requirements": len(reqs),
            "total_ambiguities": len([f for f in findings if f.finding_type == FindingType.AMBIGUITY]),
            "total_contradictions": len([f for f in findings if f.finding_type == FindingType.CONTRADICTION]),
            "total_missing": len([f for f in findings if f.finding_type == FindingType.MISSING]),
            "total_risks": len(risks)
        }
    }
