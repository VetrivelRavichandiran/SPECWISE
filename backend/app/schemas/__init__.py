"""SPECWISE Pydantic Schemas"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# --- Auth ---
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# --- Project ---
class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class ProjectResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    document_count: int = 0
    requirement_count: int = 0
    finding_count: int = 0
    risk_count: int = 0

    class Config:
        from_attributes = True


# --- Document ---
class DocumentResponse(BaseModel):
    id: int
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    status: str
    page_count: Optional[int]
    created_at: datetime
    processed_at: Optional[datetime]
    error_message: Optional[str]

    class Config:
        from_attributes = True


# --- Requirement ---
class RequirementCreate(BaseModel):
    statement: str
    category: str
    priority: str = "p3"
    requirement_type: Optional[str] = None
    evidence: Optional[str] = None
    source_page: Optional[str] = None


class RequirementUpdate(BaseModel):
    statement: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    user_notes: Optional[str] = None


class RequirementResponse(BaseModel):
    id: int
    external_id: str
    statement: str
    category: str
    priority: str
    requirement_type: Optional[str]
    status: str
    confidence: float
    source_page: Optional[str]
    source_location: Optional[str]
    evidence: Optional[str]
    user_notes: Optional[str]
    created_at: datetime
    document_filename: Optional[str] = None

    class Config:
        from_attributes = True


# --- Finding ---
class FindingResponse(BaseModel):
    id: int
    external_id: str
    finding_type: str
    title: str
    description: str
    severity: str
    suggested_clarification: Optional[str]
    potential_consequences: Optional[str]
    recommended_resolution: Optional[str]
    evidence: Optional[Dict[str, Any]]
    user_notes: Optional[str]
    resolved: bool
    created_at: datetime
    related_requirement_ids: List[int] = []

    class Config:
        from_attributes = True


# --- Risk ---
class RiskResponse(BaseModel):
    id: int
    external_id: str
    description: str
    category: str
    likelihood: int
    impact: int
    severity: str
    evidence: Optional[Dict[str, Any]]
    mitigation: Optional[str]
    user_notes: Optional[str]
    created_at: datetime
    related_requirement_ids: List[int] = []

    class Config:
        from_attributes = True


# --- Analysis Session ---
class AnalysisSessionResponse(BaseModel):
    id: int
    status: str
    started_at: datetime
    completed_at: Optional[datetime]
    requirements_extracted: int
    ambiguities_found: int
    contradictions_found: int
    missing_found: int
    risks_identified: int

    class Config:
        from_attributes = True


# --- Report ---
class ReportResponse(BaseModel):
    id: int
    title: str
    report_type: str
    generated_at: datetime
    pdf_path: Optional[str]

    class Config:
        from_attributes = True


# --- Dashboard Stats ---
class DashboardStats(BaseModel):
    total_projects: int
    total_documents: int
    total_requirements: int
    total_findings: int
    total_risks: int
    critical_findings: int
    recent_projects: List[ProjectResponse] = []


# --- AI Assistant ---
class ChatMessage(BaseModel):
    message: str


class ChatResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]] = []
    is_confident: bool = True


# --- Graph ---
class GraphNode(BaseModel):
    id: str
    type: str  # requirement, document, ambiguity, contradiction, missing, risk
    label: str
    data: Dict[str, Any] = {}


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    type: str  # derived_from, related_to, causes, indicates


class GraphData(BaseModel):
    nodes: List[GraphNode]
    edges: List[GraphEdge]


# --- Settings ---
class ProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = None


class AIStatusResponse(BaseModel):
    enabled: bool
    provider: str
    model: str
