"""SPECWISE Dashboard API"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models import User, Project, Document, Requirement, Finding, Risk, DocumentStatus
from app.schemas import DashboardStats, ProjectResponse
from sqlalchemy import func

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardStats)
def get_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    projects = db.query(Project).filter(Project.user_id == current_user.id).all()
    project_ids = [p.id for p in projects]

    total_docs = db.query(Document).filter(
        Document.project_id.in_(project_ids) if project_ids else False
    ).count() if project_ids else 0

    total_reqs = db.query(Requirement).filter(
        Requirement.project_id.in_(project_ids) if project_ids else False
    ).count() if project_ids else 0

    all_findings = db.query(Finding).filter(
        Finding.project_id.in_(project_ids) if project_ids else False
    ).all() if project_ids else []

    total_findings = len(all_findings)
    critical_findings = len([f for f in all_findings if f.severity.value in ("critical", "high")])

    total_risks = db.query(Risk).filter(
        Risk.project_id.in_(project_ids) if project_ids else False
    ).count() if project_ids else 0

    # Recent projects with stats
    recent_projects = []
    for p in sorted(projects, key=lambda x: x.updated_at or x.created_at, reverse=True)[:5]:
        stats = {
            "document_count": db.query(Document).filter(Document.project_id == p.id).count(),
            "requirement_count": db.query(Requirement).filter(Requirement.project_id == p.id).count(),
            "finding_count": db.query(Finding).filter(Finding.project_id == p.id).count(),
            "risk_count": db.query(Risk).filter(Risk.project_id == p.id).count(),
        }
        data = ProjectResponse.model_validate(p)
        data.document_count = stats["document_count"]
        data.requirement_count = stats["requirement_count"]
        data.finding_count = stats["finding_count"]
        data.risk_count = stats["risk_count"]
        recent_projects.append(data)

    return DashboardStats(
        total_projects=len(projects),
        total_documents=total_docs,
        total_requirements=total_reqs,
        total_findings=total_findings,
        total_risks=total_risks,
        critical_findings=critical_findings,
        recent_projects=recent_projects
    )
