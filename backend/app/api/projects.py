"""SPECWISE Projects API Routes"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models import (
    User, Project, Document, Requirement, Finding, Risk,
    finding_related_requirements, risk_related_requirements,
)
from app.schemas import ProjectCreate, ProjectUpdate, ProjectResponse

router = APIRouter(prefix="/api/projects", tags=["projects"])


def project_stats(db: Session, project: Project) -> dict:
    requirements = db.query(Requirement).filter(
        Requirement.project_id == project.id).all()
    scores = [r.quality_score for r in requirements if r.quality_score is not None]
    return {
        "document_count": db.query(Document).filter(Document.project_id == project.id).count(),
        "requirement_count": len(requirements),
        "finding_count": db.query(Finding).filter(Finding.project_id == project.id).count(),
        "risk_count": db.query(Risk).filter(Risk.project_id == project.id).count(),
        "avg_quality_score": round(sum(scores) / len(scores), 1) if scores else 0,
    }


@router.get("", response_model=list[ProjectResponse])
def list_projects(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    projects = db.query(Project).filter(
        Project.user_id == current_user.id
    ).order_by(Project.updated_at.desc()).offset(skip).limit(limit).all()
    result = []
    for p in projects:
        data = ProjectResponse.model_validate(p)
        stats = project_stats(db, p)
        data.document_count = stats["document_count"]
        data.requirement_count = stats["requirement_count"]
        data.finding_count = stats["finding_count"]
        data.risk_count = stats["risk_count"]
        data.avg_quality_score = stats["avg_quality_score"]
        result.append(data)
    return result


@router.post("", response_model=ProjectResponse, status_code=201)
def create_project(
    project_data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = Project(
        user_id=current_user.id,
        name=project_data.name,
        description=project_data.description
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    data = ProjectResponse.model_validate(project)
    stats = project_stats(db, project)
    data.document_count = stats["document_count"]
    data.requirement_count = stats["requirement_count"]
    data.finding_count = stats["finding_count"]
    data.risk_count = stats["risk_count"]
    data.avg_quality_score = stats["avg_quality_score"]
    return data


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    data = ProjectResponse.model_validate(project)
    stats = project_stats(db, project)
    data.document_count = stats["document_count"]
    data.requirement_count = stats["requirement_count"]
    data.finding_count = stats["finding_count"]
    data.risk_count = stats["risk_count"]
    data.avg_quality_score = stats["avg_quality_score"]
    return data


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    project_data: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if project_data.name is not None:
        project.name = project_data.name
    if project_data.description is not None:
        project.description = project_data.description
    db.commit()
    db.refresh(project)
    data = ProjectResponse.model_validate(project)
    stats = project_stats(db, project)
    data.document_count = stats["document_count"]
    data.requirement_count = stats["requirement_count"]
    data.finding_count = stats["finding_count"]
    data.risk_count = stats["risk_count"]
    data.avg_quality_score = stats["avg_quality_score"]
    return data


@router.delete("/{project_id}", status_code=204)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    req_ids = [r[0] for r in db.query(Requirement.id).filter(
        Requirement.project_id == project_id).all()]
    finding_ids = [f[0] for f in db.query(Finding.id).filter(
        Finding.project_id == project_id).all()]
    risk_ids = [r[0] for r in db.query(Risk.id).filter(
        Risk.project_id == project_id).all()]
    if req_ids or finding_ids:
        db.execute(finding_related_requirements.delete().where(
            finding_related_requirements.c.requirement_id.in_(req_ids)
            if req_ids else finding_related_requirements.c.finding_id.in_(finding_ids)))
    if req_ids or risk_ids:
        db.execute(risk_related_requirements.delete().where(
            risk_related_requirements.c.requirement_id.in_(req_ids)
            if req_ids else risk_related_requirements.c.risk_id.in_(risk_ids)))
    db.delete(project)
    db.commit()
    return None


@router.get("/{project_id}/stats")
def get_project_stats(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    stats = project_stats(db, project)
    return stats
