"""SPECWISE Analysis API Routes"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models import User, Project, AnalysisSession, ChatRecord, Document, DocumentStatus
from app.schemas import (
    AnalysisSessionResponse, ChatMessage, ChatResponse, GraphData,
    AIStatusResponse, AnalysisComparison, ChatHistoryItem,
)
from app.services.analysis_service import (
    run_full_analysis, build_evidence_graph, compare_analysis,
)
from app.services.ai_service import ai_service
from app.services.assistant_service import answer_project_question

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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    session = await run_full_analysis(db, project_id)
    if session.status == "failed":
        raise HTTPException(status_code=400, detail=session.error_message or "Analysis failed")
    return AnalysisSessionResponse.model_validate(session)


@router.get("/analysis/sessions", response_model=list[AnalysisSessionResponse])
def list_sessions(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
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
    get_project(db, project_id, current_user)
    session = db.query(AnalysisSession).filter(
        AnalysisSession.project_id == project_id
    ).order_by(AnalysisSession.started_at.desc()).first()
    if not session:
        return {"status": "never_analyzed"}
    return AnalysisSessionResponse.model_validate(session)


@router.get("/analysis/compare", response_model=AnalysisComparison)
def compare(
    project_id: int,
    from_session: int | None = None,
    to_session: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    result = compare_analysis(db, project_id, from_session, to_session)
    return AnalysisComparison(**result)


@router.get("/graph", response_model=GraphData)
def get_evidence_graph(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    return GraphData(**build_evidence_graph(db, project_id))


@router.post("/chat", response_model=ChatResponse)
async def chat(
    project_id: int,
    message: ChatMessage,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    question = message.message.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    result = await answer_project_question(db, project, question)
    db.add(ChatRecord(project_id=project_id, user_id=current_user.id,
                      role="user", content=question, method="user"))
    db.add(ChatRecord(project_id=project_id, user_id=current_user.id,
                      role="assistant", content=result["answer"],
                      sources=result.get("sources"), method=result.get("method", "rule")))
    db.commit()
    return ChatResponse(answer=result["answer"], sources=result.get("sources", []),
                        is_confident=result.get("is_confident", True),
                        method=result.get("method", "rule"))


@router.get("/chat/history", response_model=list[ChatHistoryItem])
def chat_history(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    records = db.query(ChatRecord).filter(
        ChatRecord.project_id == project_id,
        ChatRecord.user_id == current_user.id,
    ).order_by(ChatRecord.created_at.asc()).all()
    return [ChatHistoryItem.model_validate(r) for r in records]


@router.get("/ai-status", response_model=AIStatusResponse)
def get_ai_status(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    return AIStatusResponse(
        enabled=ai_service.enabled,
        provider="openai-compatible",
        model=ai_service.model,
    )
