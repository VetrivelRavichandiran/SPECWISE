"""SPECWISE Documents API Routes"""
import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.api.auth import get_current_user
from app.models import User, Project, Document, DocumentStatus
from app.schemas import DocumentResponse
from app.services.document_service import (
    validate_file, process_document, delete_document_file, reprocess_document,
)

router = APIRouter(prefix="/api/projects/{project_id}/documents", tags=["documents"])


def get_project(db: Session, project_id: int, user: User) -> Project:
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    docs = db.query(Document).filter(
        Document.project_id == project_id
    ).order_by(Document.created_at.desc()).all()
    return [DocumentResponse.model_validate(d) for d in docs]


@router.post("", response_model=DocumentResponse, status_code=201)
async def upload_document(
    project_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)

    # Read file content
    content = await file.read()

    # Validate
    valid, error = validate_file(content, file.filename)
    if not valid:
        raise HTTPException(status_code=400, detail=error)

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else "txt"
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    storage_path = f"project_{project_id}/{unique_name}"

    doc = Document(
        project_id=project_id,
        filename=unique_name,
        original_filename=file.filename,
        file_type=ext,
        file_size=len(content),
        storage_path=storage_path
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # Process asynchronously-ish (sync for now)
    success = process_document(db, doc, content)
    if not success:
        db.refresh(doc)
    return DocumentResponse.model_validate(doc)


@router.get("/{doc_id}", response_model=DocumentResponse)
def get_document(
    project_id: int,
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).join(Project).filter(
        Document.id == doc_id,
        Document.project_id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return DocumentResponse.model_validate(doc)


@router.delete("/{doc_id}", status_code=204)
def delete_document(
    project_id: int,
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).join(Project).filter(
        Document.id == doc_id,
        Document.project_id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    delete_document_file(doc)
    db.delete(doc)
    db.commit()
    return None


@router.post("/{doc_id}/reprocess", response_model=DocumentResponse)
def reprocess(
    project_id: int,
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).join(Project).filter(
        Document.id == doc_id,
        Document.project_id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    reprocess_document(db, doc)
    db.refresh(doc)
    return DocumentResponse.model_validate(doc)


@router.get("/{doc_id}/text")
def get_document_text(
    project_id: int,
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).join(Project).filter(
        Document.id == doc_id,
        Document.project_id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return {
        "filename": doc.original_filename,
        "text": doc.extracted_text or "",
        "status": doc.status.value,
        "page_count": doc.page_count
    }
