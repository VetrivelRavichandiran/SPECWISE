"""SPECWISE Findings API Routes"""
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.core.database import get_db
from app.core.utils import to_enum
from app.api.auth import get_current_user
from app.models import (
    User, Project, Finding, FindingType, Severity, IssueEvent,
)
from app.schemas import FindingResponse, FindingUpdate

router = APIRouter(prefix="/api/projects/{project_id}/findings", tags=["findings"])

ALLOWED_STATUS = {"open", "under_review", "resolved", "dismissed"}
ALLOWED_PRIORITY = {"p1", "p2", "p3", "p4"}


def get_project(db: Session, project_id: int, user: User) -> Project:
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def serialize(f: Finding) -> FindingResponse:
    data = FindingResponse.model_validate(f)
    data.related_requirement_ids = [r.id for r in f.related_requirements]
    return data


@router.get("/summary")
def get_findings_summary(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    findings = db.query(Finding).filter(Finding.project_id == project_id).all()
    summary = {
        "total": len(findings),
        "by_type": {},
        "by_severity": {},
        "by_status": {"open": 0, "under_review": 0, "resolved": 0, "dismissed": 0},
        "unresolved": 0,
        "critical": 0,
    }
    for f in findings:
        ft = f.finding_type.value if hasattr(f.finding_type, "value") else f.finding_type
        summary["by_type"][ft] = summary["by_type"].get(ft, 0) + 1
        sv = f.severity.value if hasattr(f.severity, "value") else f.severity
        summary["by_severity"][sv] = summary["by_severity"].get(sv, 0) + 1
        status = f.status or ("resolved" if f.resolved else "open")
        summary["by_status"][status] = summary["by_status"].get(status, 0) + 1
        if status in ("open", "under_review"):
            summary["unresolved"] += 1
        if sv in ("critical", "high"):
            summary["critical"] += 1
    return summary


@router.get("", response_model=list[FindingResponse])
def list_findings(
    project_id: int,
    finding_type: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    subtype: str | None = None,
    resolved: bool | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    query = db.query(Finding).filter(Finding.project_id == project_id)
    if finding_type:
        query = query.filter(Finding.finding_type == to_enum(
            FindingType, finding_type, FindingType.AMBIGUITY))
    if severity:
        query = query.filter(Finding.severity == to_enum(
            Severity, severity, Severity.MEDIUM))
    if status:
        query = query.filter(Finding.status == status)
    if subtype:
        query = query.filter(Finding.subtype == subtype)
    if resolved is not None:
        query = query.filter(Finding.resolved == resolved)
    if search:
        query = query.filter(or_(
            Finding.title.ilike(f"%{search}%"),
            Finding.description.ilike(f"%{search}%"),
            Finding.external_id.ilike(f"%{search}%"),
        ))
    findings = query.order_by(Finding.created_at.desc()).offset(
        max(0, skip)).limit(min(max(1, limit), 500)).all()
    return [serialize(f) for f in findings]


@router.get("/{finding_id}", response_model=FindingResponse)
def get_finding(
    project_id: int,
    finding_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    f = db.query(Finding).filter(
        Finding.id == finding_id,
        Finding.project_id == project_id,
    ).first()
    if not f:
        raise HTTPException(status_code=404, detail="Finding not found")
    return serialize(f)


@router.get("/{finding_id}/history")
def get_finding_history(
    project_id: int,
    finding_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    events = db.query(IssueEvent).filter(
        IssueEvent.project_id == project_id,
        IssueEvent.entity_type == "finding",
        IssueEvent.entity_id == finding_id,
    ).order_by(IssueEvent.created_at.asc()).all()
    return [
        {"id": e.id, "action": e.action, "old_value": e.old_value,
         "new_value": e.new_value, "note": e.note,
         "created_at": e.created_at}
        for e in events
    ]


@router.put("/{finding_id}", response_model=FindingResponse)
def update_finding(
    project_id: int,
    finding_id: int,
    updates: FindingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    f = db.query(Finding).filter(
        Finding.id == finding_id,
        Finding.project_id == project_id,
    ).first()
    if not f:
        raise HTTPException(status_code=404, detail="Finding not found")

    new_status = updates.status
    if new_status is None and updates.resolved is not None:
        new_status = "resolved" if updates.resolved else "open"
    if new_status is not None:
        if new_status not in ALLOWED_STATUS:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status. Use one of: {', '.join(sorted(ALLOWED_STATUS))}")
        if new_status == "dismissed" and not updates.resolution_reason:
            raise HTTPException(status_code=400,
                                detail="A reason is required to dismiss a finding")
        old_status = f.status or ("resolved" if f.resolved else "open")
        if new_status != old_status:
            f.status = new_status
            f.resolved = new_status == "resolved"
            f.reviewed_at = datetime.now()
            db.add(IssueEvent(
                project_id=project_id, entity_type="finding", entity_id=f.id,
                action="status_change", old_value=old_status, new_value=new_status,
                note=updates.resolution_reason or updates.user_notes))

    if updates.priority is not None:
        if updates.priority not in ALLOWED_PRIORITY:
            raise HTTPException(status_code=400, detail="Invalid priority")
        if f.priority != updates.priority:
            db.add(IssueEvent(
                project_id=project_id, entity_type="finding", entity_id=f.id,
                action="priority_change", old_value=f.priority,
                new_value=updates.priority))
            f.priority = updates.priority
    if updates.resolution_reason is not None:
        f.resolution_reason = updates.resolution_reason
    if updates.user_notes is not None:
        f.user_notes = updates.user_notes

    db.commit()
    db.refresh(f)
    return serialize(f)
