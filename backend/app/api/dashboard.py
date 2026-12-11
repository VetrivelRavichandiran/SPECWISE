"""SPECWISE Dashboard API"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models import User, Project, Document, Requirement, Finding, Risk
from app.schemas import DashboardStats, ProjectResponse

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardStats)
def get_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    projects = db.query(Project).filter(Project.user_id == current_user.id).all()
    project_ids = [p.id for p in projects]

    if project_ids:
        total_docs = db.query(Document).filter(
            Document.project_id.in_(project_ids)).count()
        total_reqs = db.query(Requirement).filter(
            Requirement.project_id.in_(project_ids)).count()
        all_findings = db.query(Finding).filter(
            Finding.project_id.in_(project_ids)).all()
        all_risks = db.query(Risk).filter(
            Risk.project_id.in_(project_ids)).all()
        avg_quality = db.query(Requirement).filter(
            Requirement.project_id.in_(project_ids)).with_entities(
            Requirement.quality_score).all()
    else:
        total_docs = total_reqs = 0
        all_findings, all_risks, avg_quality = [], [], []

    critical_findings = len([
        f for f in all_findings
        if f.severity.value in ("critical", "high")
        and (f.status or "open") in ("open", "under_review")
    ])
    resolved_findings = len([f for f in all_findings
                             if (f.status or "") == "resolved"])
    open_risks = len([r for r in all_risks
                      if (r.resolution_status or "open") == "open"])
    quality_values = [q[0] for q in avg_quality if q[0] is not None]
    quality_score = round(sum(quality_values) / len(quality_values), 1) if quality_values else 0

    recent_projects = []
    for p in sorted(projects, key=lambda x: x.updated_at or x.created_at, reverse=True)[:5]:
        reqs = db.query(Requirement).filter(Requirement.project_id == p.id).all()
        scores = [r.quality_score for r in reqs if r.quality_score is not None]
        data = ProjectResponse.model_validate(p)
        data.document_count = db.query(Document).filter(Document.project_id == p.id).count()
        data.requirement_count = len(reqs)
        data.finding_count = db.query(Finding).filter(Finding.project_id == p.id).count()
        data.risk_count = db.query(Risk).filter(Risk.project_id == p.id).count()
        data.avg_quality_score = round(sum(scores) / len(scores), 1) if scores else 0
        recent_projects.append(data)

    return DashboardStats(
        total_projects=len(projects),
        total_documents=total_docs,
        total_requirements=total_reqs,
        total_findings=len(all_findings),
        total_risks=len(all_risks),
        critical_findings=critical_findings,
        resolved_findings=resolved_findings,
        open_risks=open_risks,
        avg_quality_score=quality_score,
        recent_projects=recent_projects,
    )
