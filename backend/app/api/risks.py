"""SPECWISE Risks API Routes"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models import User, Project, Risk
from app.schemas import RiskResponse

router = APIRouter(prefix="/api/projects/{project_id}/risks", tags=["risks"])


def get_project(db: Session, project_id: int, user: User) -> Project:
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("/matrix")
def get_risk_matrix(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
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
            "low": len([r for r in risks if r.severity.value == "low"])
        }
    }


@router.get("/summary")
def get_risks_summary(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    risks = db.query(Risk).filter(Risk.project_id == project_id).all()
    return {
        "total": len(risks),
        "by_severity": {
            "critical": len([r for r in risks if r.severity.value == "critical"]),
            "high": len([r for r in risks if r.severity.value == "high"]),
            "medium": len([r for r in risks if r.severity.value == "medium"]),
            "low": len([r for r in risks if r.severity.value == "low"])
        },
        "avg_likelihood": sum(r.likelihood for r in risks) / len(risks) if risks else 0,
        "avg_impact": sum(r.impact for r in risks) / len(risks) if risks else 0
    }


@router.get("", response_model=list[RiskResponse])
def list_risks(
    project_id: int,
    severity: str | None = None,
    category: str | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    query = db.query(Risk).filter(Risk.project_id == project_id)
    if severity:
        query = query.filter(Risk.severity == severity)
    if category:
        query = query.filter(Risk.category == category)
    risks = query.order_by(Risk.severity, Risk.external_id).offset(skip).limit(limit).all()
    results = []
    for r in risks:
        data = RiskResponse.model_validate(r)
        data.related_requirement_ids = [req.id for req in r.related_requirements]
        results.append(data)
    return results


@router.get("/{risk_id}", response_model=RiskResponse)
def get_risk(
    project_id: int,
    risk_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    r = db.query(Risk).join(Project).filter(
        Risk.id == risk_id,
        Risk.project_id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not r:
        raise HTTPException(status_code=404, detail="Risk not found")
    data = RiskResponse.model_validate(r)
    data.related_requirement_ids = [req.id for req in r.related_requirements]
    return data


@router.put("/{risk_id}", response_model=RiskResponse)
def update_risk(
    project_id: int,
    risk_id: int,
    updates: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    r = db.query(Risk).join(Project).filter(
        Risk.id == risk_id,
        Risk.project_id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not r:
        raise HTTPException(status_code=404, detail="Risk not found")
    if "user_notes" in updates:
        r.user_notes = updates["user_notes"]
    db.commit()
    db.refresh(r)
    data = RiskResponse.model_validate(r)
    data.related_requirement_ids = [req.id for req in r.related_requirements]
    return data
