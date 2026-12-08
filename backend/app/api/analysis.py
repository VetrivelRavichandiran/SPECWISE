"""SPECWISE Analysis API Routes"""
import asyncio
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models import User, Project, AnalysisSession
from app.schemas import AnalysisSessionResponse
from app.services.analysis_service import run_full_analysis, build_evidence_graph, generate_report_data
from app.services.ai_service import ai_service
from app.schemas import ChatMessage, ChatResponse, GraphData, AIStatusResponse

router = APIRouter(prefix="/api/projects/{project_id}", tags=["analysis"])


def get_project(db: Session, project_id: int, user: User) -> Project:
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.post("/analyze", response_model=AnalysisSessionResponse)
async def run_analysis(
    project_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    session = await run_full_analysis(db, project_id)
    return AnalysisSessionResponse.model_validate(session)


@router.get("/analysis/sessions", response_model=list[AnalysisSessionResponse])
def list_sessions(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    sessions = db.query(AnalysisSession).filter(
        AnalysisSession.project_id == project_id
    ).order_by(AnalysisSession.started_at.desc()).all()
    return [AnalysisSessionResponse.model_validate(s) for s in sessions]


@router.get("/analysis/latest")
def get_latest_session(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    session = db.query(AnalysisSession).filter(
        AnalysisSession.project_id == project_id
    ).order_by(AnalysisSession.started_at.desc()).first()
    if not session:
        return {"status": "never_analyzed"}
    return AnalysisSessionResponse.model_validate(session)


@router.get("/graph", response_model=GraphData)
def get_evidence_graph(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    graph = build_evidence_graph(db, project_id)
    return GraphData(**graph)


@router.post("/chat", response_model=ChatResponse)
async def chat(
    project_id: int,
    message: ChatMessage,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    from app.models import Document, DocumentStatus
    docs = db.query(Document).filter(
        Document.project_id == project_id,
        Document.status == DocumentStatus.PROCESSED
    ).all()
    context = "\n\n".join([d.extracted_text or "" for d in docs])
    if not context.strip():
        return ChatResponse(
            answer="No processed documents available for this project. Please upload and process documents first.",
            is_confident=False
        )
    result = await ai_service.chat(message.message, context)
    return ChatResponse(answer=result["answer"], is_confident=result.get("is_confident", True))


@router.get("/ai-status", response_model=AIStatusResponse)
def get_ai_status(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return AIStatusResponse(
        enabled=ai_service.enabled,
        provider="openai",
        model=ai_service.model
    )
