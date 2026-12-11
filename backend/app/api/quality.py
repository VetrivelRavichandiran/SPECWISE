"""Requirement quality analytics API."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models import User, Project, Requirement, AnalysisSession
from app.schemas import QualitySummary
from app.services.quality_service import build_quality_summary

router = APIRouter(prefix="/api/projects/{project_id}/quality", tags=["quality"])


def get_project(db: Session, project_id: int, user: User) -> Project:
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("", response_model=QualitySummary)
def get_quality(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    reqs = db.query(Requirement).filter(
        Requirement.project_id == project_id).all()
    return QualitySummary(**build_quality_summary(reqs))


@router.get("/history")
def quality_history(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    sessions = db.query(AnalysisSession).filter(
        AnalysisSession.project_id == project_id,
        AnalysisSession.status == "completed",
    ).order_by(AnalysisSession.completed_at.asc()).all()
    return [
        {"session_id": s.id,
         "completed_at": s.completed_at,
         "avg_quality_score": s.avg_quality_score,
         "requirements": s.requirements_extracted,
         "conflicts": s.conflicts_found,
         "findings": s.ambiguities_found + s.contradictions_found + s.missing_found}
        for s in sessions
    ]
