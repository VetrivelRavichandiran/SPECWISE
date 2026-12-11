"""SPECWISE Requirements API Routes"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.core.database import get_db
from app.core.utils import to_enum
from app.api.auth import get_current_user
from app.models import (
    User, Project, Requirement, RequirementCategory, RequirementPriority,
    RequirementStatus, RequirementRelationship,
)
from app.schemas import RequirementResponse, RequirementUpdate, RequirementCreate
from app.services.relationship_service import compute_impact
from app.services.quality_service import score_requirement, _dominant_variants

router = APIRouter(prefix="/api/projects/{project_id}/requirements", tags=["requirements"])


def get_project(db: Session, project_id: int, user: User) -> Project:
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def recalculate_quality(db: Session, req: Requirement) -> None:
    others = [r.statement for r in db.query(Requirement).filter(
        Requirement.project_id == req.project_id,
        Requirement.id != req.id).all()]
    statements = others + [req.statement]
    quality = score_requirement(
        req.statement, req.category.value if hasattr(req.category, "value") else req.category,
        req.evidence, req.source_location, req.page_number,
        statements, _dominant_variants(statements))
    req.quality_score = quality["quality_score"]
    req.clarity_score = quality["scores"]["clarity"]
    req.completeness_score = quality["scores"]["completeness"]
    req.testability_score = quality["scores"]["testability"]
    req.consistency_score = quality["scores"]["consistency"]
    req.traceability_score = quality["scores"]["traceability"]
    req.measurability_score = quality["scores"]["measurability"]
    req.quality_issues = quality["issues"]


def serialize(req: Requirement) -> RequirementResponse:
    data = RequirementResponse.model_validate(req)
    if req.source_location:
        data.document_filename = req.source_location
    data.related_finding_ids = [f.id for f in req.related_findings]
    return data


@router.get("", response_model=list[RequirementResponse])
def list_requirements(
    project_id: int,
    category: str | None = None,
    priority: str | None = None,
    status: str | None = None,
    search: str | None = None,
    min_quality: float | None = None,
    max_quality: float | None = None,
    sort: str = "external_id",
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    query = db.query(Requirement).filter(Requirement.project_id == project_id)
    if category:
        query = query.filter(Requirement.category == to_enum(
            RequirementCategory, category, RequirementCategory.FUNCTIONAL))
    if priority:
        query = query.filter(Requirement.priority == to_enum(
            RequirementPriority, priority, RequirementPriority.P3))
    if status:
        query = query.filter(Requirement.status == to_enum(
            RequirementStatus, status, RequirementStatus.EXTRACTED))
    if search:
        query = query.filter(or_(
            Requirement.statement.ilike(f"%{search}%"),
            Requirement.external_id.ilike(f"%{search}%"),
            Requirement.evidence.ilike(f"%{search}%"),
        ))
    if min_quality is not None:
        query = query.filter(Requirement.quality_score >= min_quality)
    if max_quality is not None:
        query = query.filter(Requirement.quality_score <= max_quality)

    sort_map = {
        "quality_asc": Requirement.quality_score.asc(),
        "quality_desc": Requirement.quality_score.desc(),
        "external_id": Requirement.external_id.asc(),
    }
    query = query.order_by(sort_map.get(sort, Requirement.external_id.asc()))
    reqs = query.offset(max(0, skip)).limit(min(max(1, limit), 500)).all()
    return [serialize(r) for r in reqs]


@router.post("", response_model=RequirementResponse, status_code=201)
def create_requirement(
    project_id: int,
    req_data: RequirementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    count = db.query(Requirement).filter(Requirement.project_id == project_id).count()
    category = to_enum(RequirementCategory, req_data.category,
                       RequirementCategory.FUNCTIONAL)
    priority = to_enum(RequirementPriority, req_data.priority,
                       RequirementPriority.P3)
    req = Requirement(
        project_id=project_id,
        external_id=f"REQ-P{project_id}-{count + 1:03d}",
        statement=req_data.statement,
        category=category,
        priority=priority,
        requirement_type=req_data.requirement_type,
        evidence=req_data.evidence,
        source_page=req_data.source_page,
        analysis_method="manual",
        confidence=0.9,
    )
    db.add(req)
    db.flush()
    recalculate_quality(db, req)
    db.commit()
    db.refresh(req)
    return serialize(req)


@router.get("/{req_id}", response_model=RequirementResponse)
def get_requirement(
    project_id: int,
    req_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    req = db.query(Requirement).filter(
        Requirement.id == req_id,
        Requirement.project_id == project_id,
    ).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    return serialize(req)


@router.get("/{req_id}/impact")
def get_requirement_impact(
    project_id: int,
    req_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    result = compute_impact(db, project_id, req_id)
    if not result:
        raise HTTPException(status_code=404, detail="Requirement not found")
    return result


@router.get("/{req_id}/relationships")
def get_requirement_relationships(
    project_id: int,
    req_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    req = db.query(Requirement).filter(
        Requirement.id == req_id, Requirement.project_id == project_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    rels = db.query(RequirementRelationship).filter(
        RequirementRelationship.project_id == project_id,
        or_(RequirementRelationship.source_id == req_id,
            RequirementRelationship.target_id == req_id),
    ).all()
    reqs = {r.id: r for r in db.query(Requirement).filter(
        Requirement.project_id == project_id).all()}
    return [
        {
            "id": rel.id,
            "source_id": rel.source_id,
            "source_external_id": reqs[rel.source_id].external_id if rel.source_id in reqs else None,
            "target_id": rel.target_id,
            "target_external_id": reqs[rel.target_id].external_id if rel.target_id in reqs else None,
            "rel_type": rel.rel_type,
            "confidence": rel.confidence,
            "explanation": rel.explanation,
            "status": rel.status,
        }
        for rel in rels
    ]


@router.put("/{req_id}", response_model=RequirementResponse)
def update_requirement(
    project_id: int,
    req_id: int,
    req_data: RequirementUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    req = db.query(Requirement).filter(
        Requirement.id == req_id,
        Requirement.project_id == project_id,
    ).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    if req_data.statement is not None:
        req.statement = req_data.statement
    if req_data.category is not None:
        req.category = to_enum(RequirementCategory, req_data.category, req.category)
    if req_data.priority is not None:
        req.priority = to_enum(RequirementPriority, req_data.priority, req.priority)
    if req_data.status is not None:
        req.status = to_enum(RequirementStatus, req_data.status, req.status)
    if req_data.user_notes is not None:
        req.user_notes = req_data.user_notes
    recalculate_quality(db, req)
    db.commit()
    db.refresh(req)
    return serialize(req)


@router.delete("/{req_id}", status_code=204)
def delete_requirement(
    project_id: int,
    req_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    req = db.query(Requirement).filter(
        Requirement.id == req_id,
        Requirement.project_id == project_id,
    ).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    db.query(RequirementRelationship).filter(
        RequirementRelationship.project_id == project_id,
        or_(RequirementRelationship.source_id == req_id,
            RequirementRelationship.target_id == req_id),
    ).delete(synchronize_session=False)
    db.delete(req)
    db.commit()
    return None
