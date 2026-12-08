"""SPECWISE Requirements API Routes"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models import User, Project, Requirement
from app.schemas import RequirementResponse, RequirementUpdate, RequirementCreate
from sqlalchemy import or_

router = APIRouter(prefix="/api/projects/{project_id}/requirements", tags=["requirements"])


def get_project(db: Session, project_id: int, user: User) -> Project:
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("", response_model=list[RequirementResponse])
def list_requirements(
    project_id: int,
    category: str | None = None,
    priority: str | None = None,
    status: str | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    query = db.query(Requirement).filter(Requirement.project_id == project_id)
    if category:
        query = query.filter(Requirement.category == category)
    if priority:
        query = query.filter(Requirement.priority == priority)
    if status:
        query = query.filter(Requirement.status == status)
    if search:
        query = query.filter(
            or_(
                Requirement.statement.ilike(f"%{search}%"),
                Requirement.external_id.ilike(f"%{search}%")
            )
        )
    reqs = query.order_by(Requirement.external_id).offset(skip).limit(limit).all()
    results = []
    for r in reqs:
        data = RequirementResponse.model_validate(r)
        if r.source_location:
            data.document_filename = r.source_location
        results.append(data)
    return results


@router.post("", response_model=RequirementResponse, status_code=201)
def create_requirement(
    project_id: int,
    req_data: RequirementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    count = db.query(Requirement).filter(Requirement.project_id == project_id).count()
    req = Requirement(
        project_id=project_id,
        external_id=f"REQ-P{project_id}-{count+1:03d}",
        statement=req_data.statement,
        category=req_data.category,
        priority=req_data.priority,
        requirement_type=req_data.requirement_type,
        evidence=req_data.evidence,
        source_page=req_data.source_page
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return RequirementResponse.model_validate(req)


@router.get("/{req_id}", response_model=RequirementResponse)
def get_requirement(
    project_id: int,
    req_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    req = db.query(Requirement).join(Project).filter(
        Requirement.id == req_id,
        Requirement.project_id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    data = RequirementResponse.model_validate(req)
    if req.source_location:
        data.document_filename = req.source_location
    return data


@router.put("/{req_id}", response_model=RequirementResponse)
def update_requirement(
    project_id: int,
    req_id: int,
    req_data: RequirementUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    req = db.query(Requirement).join(Project).filter(
        Requirement.id == req_id,
        Requirement.project_id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    if req_data.statement is not None:
        req.statement = req_data.statement
    if req_data.category is not None:
        req.category = req_data.category
    if req_data.priority is not None:
        req.priority = req_data.priority
    if req_data.status is not None:
        req.status = req_data.status
    if req_data.user_notes is not None:
        req.user_notes = req_data.user_notes
    db.commit()
    db.refresh(req)
    return RequirementResponse.model_validate(req)


@router.delete("/{req_id}", status_code=204)
def delete_requirement(
    project_id: int,
    req_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    req = db.query(Requirement).join(Project).filter(
        Requirement.id == req_id,
        Requirement.project_id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    db.delete(req)
    db.commit()
    return None
