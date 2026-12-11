"""Requirement relationship review API."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models import User, Project, Requirement, RequirementRelationship, IssueEvent
from app.schemas import RelationshipResponse, RelationshipUpdate

router = APIRouter(prefix="/api/projects/{project_id}/relationships", tags=["relationships"])

REL_TYPES = {"depends_on", "implements", "conflicts_with", "duplicates",
             "supports", "refines", "impacts"}
STATUSES = {"detected", "accepted", "rejected"}


def get_project(db: Session, project_id: int, user: User) -> Project:
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("", response_model=list[RelationshipResponse])
def list_relationships(
    project_id: int,
    rel_type: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    query = db.query(RequirementRelationship).filter(
        RequirementRelationship.project_id == project_id)
    if rel_type:
        query = query.filter(RequirementRelationship.rel_type == rel_type)
    if status:
        query = query.filter(RequirementRelationship.status == status)
    rels = query.order_by(RequirementRelationship.confidence.desc()).all()
    reqs = {r.id: r for r in db.query(Requirement).filter(
        Requirement.project_id == project_id).all()}
    results = []
    for rel in rels:
        source = reqs.get(rel.source_id)
        target = reqs.get(rel.target_id)
        data = RelationshipResponse.model_validate(rel)
        data.source_external_id = source.external_id if source else None
        data.target_external_id = target.external_id if target else None
        data.source_statement = source.statement if source else None
        data.target_statement = target.statement if target else None
        results.append(data)
    return results


@router.get("/summary")
def relationship_summary(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    rels = db.query(RequirementRelationship).filter(
        RequirementRelationship.project_id == project_id).all()
    by_type = {}
    by_status = {}
    for rel in rels:
        by_type[rel.rel_type] = by_type.get(rel.rel_type, 0) + 1
        by_status[rel.status] = by_status.get(rel.status, 0) + 1
    return {"total": len(rels), "by_type": by_type, "by_status": by_status,
            "conflicts": len([r for r in rels if r.rel_type == "conflicts_with"]),
            "duplicates": len([r for r in rels if r.rel_type == "duplicates"]),
            "dependencies": len([r for r in rels if r.rel_type == "depends_on"])}


@router.put("/{rel_id}", response_model=RelationshipResponse)
def review_relationship(
    project_id: int,
    rel_id: int,
    updates: RelationshipUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    rel = db.query(RequirementRelationship).filter(
        RequirementRelationship.id == rel_id,
        RequirementRelationship.project_id == project_id,
    ).first()
    if not rel:
        raise HTTPException(status_code=404, detail="Relationship not found")
    if updates.status is not None:
        if updates.status not in STATUSES:
            raise HTTPException(status_code=400, detail="Invalid relationship status")
        db.add(IssueEvent(
            project_id=project_id, entity_type="relationship", entity_id=rel.id,
            action="review", old_value=rel.status, new_value=updates.status))
        rel.status = updates.status
    if updates.rel_type is not None:
        if updates.rel_type not in REL_TYPES:
            raise HTTPException(status_code=400, detail="Invalid relationship type")
        rel.rel_type = updates.rel_type
    db.commit()
    db.refresh(rel)

    reqs = {r.id: r for r in db.query(Requirement).filter(
        Requirement.project_id == project_id).all()}
    data = RelationshipResponse.model_validate(rel)
    source = reqs.get(rel.source_id)
    target = reqs.get(rel.target_id)
    data.source_external_id = source.external_id if source else None
    data.target_external_id = target.external_id if target else None
    data.source_statement = source.statement if source else None
    data.target_statement = target.statement if target else None
    return data
