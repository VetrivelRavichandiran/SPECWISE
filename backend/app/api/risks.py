"""SPECWISE Risks API Routes"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.utils import to_enum
from app.api.auth import get_current_user
from app.models import User, Project, Risk, Severity, IssueEvent
from app.schemas import RiskResponse, RiskUpdate

router = APIRouter(prefix="/api/projects/{project_id}/risks", tags=["risks"])

ALLOWED_STATUS = {"open", "mitigated", "accepted", "closed"}


def get_project(db: Session, project_id: int, user: User) -> Project:
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def serialize(r: Risk) -> RiskResponse:
    data = RiskResponse.model_validate(r)
    data.related_requirement_ids = [req.id for req in r.related_requirements]
    return data


@router.get("/matrix")
def get_risk_matrix(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    risks = db.query(Risk).filter(Risk.project_id == project_id).all()
    matrix = [[0 for _ in range(5)] for _ in range(5)]
    for r in risks:
        lik = min(5, max(1, r.likelihood))
        imp = min(5, max(1, r.impact))
        matrix[lik - 1][imp - 1] += 1
    return {
        "matrix": matrix,
        "total": len(risks),
        "by_severity": {
            "critical": len([r for r in risks if r.severity.value == "critical"]),
            "high": len([r for r in risks if r.severity.value == "high"]),
            "medium": len([r for r in risks if r.severity.value == "medium"]),
            "low": len([r for r in risks if r.severity.value == "low"]),
        },
        "by_status": {s: len([r for r in risks if (r.resolution_status or "open") == s])
                      for s in ALLOWED_STATUS},
    }


@router.get("/summary")
def get_risks_summary(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    risks = db.query(Risk).filter(Risk.project_id == project_id).all()
    return {
        "total": len(risks),
        "by_severity": {
            "critical": len([r for r in risks if r.severity.value == "critical"]),
            "high": len([r for r in risks if r.severity.value == "high"]),
            "medium": len([r for r in risks if r.severity.value == "medium"]),
            "low": len([r for r in risks if r.severity.value == "low"]),
        },
        "open": len([r for r in risks if (r.resolution_status or "open") == "open"]),
        "avg_likelihood": round(sum(r.likelihood for r in risks) / len(risks), 1) if risks else 0,
        "avg_impact": round(sum(r.impact for r in risks) / len(risks), 1) if risks else 0,
    }


@router.get("", response_model=list[RiskResponse])
def list_risks(
    project_id: int,
    severity: str | None = None,
    category: str | None = None,
    resolution_status: str | None = None,
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    query = db.query(Risk).filter(Risk.project_id == project_id)
    if severity:
        query = query.filter(Risk.severity == to_enum(Severity, severity, Severity.MEDIUM))
    if category:
        query = query.filter(Risk.category == category)
    if resolution_status:
        query = query.filter(Risk.resolution_status == resolution_status)
    risks = query.order_by(Risk.severity, Risk.external_id).offset(
        max(0, skip)).limit(min(max(1, limit), 500)).all()
    return [serialize(r) for r in risks]


@router.get("/{risk_id}", response_model=RiskResponse)
def get_risk(
    project_id: int,
    risk_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    r = db.query(Risk).filter(
        Risk.id == risk_id, Risk.project_id == project_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Risk not found")
    return serialize(r)


@router.put("/{risk_id}", response_model=RiskResponse)
def update_risk(
    project_id: int,
    risk_id: int,
    updates: RiskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    r = db.query(Risk).filter(
        Risk.id == risk_id, Risk.project_id == project_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Risk not found")
    if updates.resolution_status is not None:
        if updates.resolution_status not in ALLOWED_STATUS:
            raise HTTPException(status_code=400,
                                detail=f"Invalid status. Use one of: {', '.join(sorted(ALLOWED_STATUS))}")
        if r.resolution_status != updates.resolution_status:
            db.add(IssueEvent(
                project_id=project_id, entity_type="risk", entity_id=r.id,
                action="status_change", old_value=r.resolution_status,
                new_value=updates.resolution_status, note=updates.user_notes))
            r.resolution_status = updates.resolution_status
    if updates.priority is not None:
        r.priority = updates.priority
    if updates.user_notes is not None:
        r.user_notes = updates.user_notes
    db.commit()
    db.refresh(r)
    return serialize(r)
