"""SPECWISE Findings API Routes"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models import User, Project, Finding, FindingType
from app.schemas import FindingResponse
from sqlalchemy import or_

router = APIRouter(prefix="/api/projects/{project_id}/findings", tags=["findings"])


def get_project(db: Session, project_id: int, user: User) -> Project:
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("/summary")
def get_findings_summary(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    findings = db.query(Finding).filter(Finding.project_id == project_id).all()
    summary = {
        "total": len(findings),
        "by_type": {},
        "by_severity": {},
        "unresolved": 0,
        "critical": 0
    }
    for f in findings:
        ft = f.finding_type.value
        summary["by_type"][ft] = summary["by_type"].get(ft, 0) + 1
        sv = f.severity.value
        summary["by_severity"][sv] = summary["by_severity"].get(sv, 0) + 1
        if not f.resolved:
            summary["unresolved"] += 1
        if f.severity.value in ("critical", "high"):
            summary["critical"] += 1
    return summary


@router.get("", response_model=list[FindingResponse])
def list_findings(
    project_id: int,
    finding_type: str | None = None,
    severity: str | None = None,
    resolved: bool | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    query = db.query(Finding).filter(Finding.project_id == project_id)
    if finding_type:
        query = query.filter(Finding.finding_type == finding_type)
    if severity:
        query = query.filter(Finding.severity == severity)
    if resolved is not None:
        query = query.filter(Finding.resolved == resolved)
    if search:
        query = query.filter(
            or_(
                Finding.title.ilike(f"%{search}%"),
                Finding.description.ilike(f"%{search}%"),
                Finding.external_id.ilike(f"%{search}%")
            )
        )
    findings = query.order_by(Finding.created_at.desc()).offset(skip).limit(limit).all()
    results = []
    for f in findings:
        data = FindingResponse.model_validate(f)
        data.related_requirement_ids = [r.id for r in f.related_requirements]
        results.append(data)
    return results


@router.get("/{finding_id}", response_model=FindingResponse)
def get_finding(
    project_id: int,
    finding_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    f = db.query(Finding).join(Project).filter(
        Finding.id == finding_id,
        Finding.project_id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not f:
        raise HTTPException(status_code=404, detail="Finding not found")
    data = FindingResponse.model_validate(f)
    data.related_requirement_ids = [r.id for r in f.related_requirements]
    return data


@router.put("/{finding_id}", response_model=FindingResponse)
def update_finding(
    project_id: int,
    finding_id: int,
    updates: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    f = db.query(Finding).join(Project).filter(
        Finding.id == finding_id,
        Finding.project_id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not f:
        raise HTTPException(status_code=404, detail="Finding not found")
    if "user_notes" in updates:
        f.user_notes = updates["user_notes"]
    if "resolved" in updates:
        f.resolved = updates["resolved"]
    db.commit()
    db.refresh(f)
    data = FindingResponse.model_validate(f)
    data.related_requirement_ids = [r.id for r in f.related_requirements]
    return data
