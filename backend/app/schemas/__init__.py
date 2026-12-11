"""SPECWISE Pydantic Schemas"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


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


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = None


class PasswordUpdate(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)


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
    avg_quality_score: float = 0.0

    class Config:
        from_attributes = True


# --- Document ---
class DocumentResponse(BaseModel):
    id: int
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    version: int = 1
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
    page_number: Optional[int] = None
    source_location: Optional[str]
    evidence: Optional[str]
    analysis_method: Optional[str] = None
    quality_score: float = 0.0
    clarity_score: float = 0.0
    completeness_score: float = 0.0
    testability_score: float = 0.0
    consistency_score: float = 0.0
    traceability_score: float = 0.0
    measurability_score: float = 0.0
    quality_issues: Optional[List[Any]] = None
    user_notes: Optional[str]
    created_at: datetime
    document_filename: Optional[str] = None
    related_finding_ids: List[int] = []

    class Config:
        from_attributes = True


# --- Finding ---
class FindingResponse(BaseModel):
    id: int
    external_id: str
    finding_type: str
    subtype: Optional[str] = None
    title: str
    description: str
    severity: str
    priority: Optional[str] = "p3"
    confidence: Optional[float] = 0.7
    analysis_method: Optional[str] = "rule"
    suggested_clarification: Optional[str]
    potential_consequences: Optional[str]
    recommended_resolution: Optional[str]
    evidence: Optional[Dict[str, Any]]
    user_notes: Optional[str]
    status: Optional[str] = "open"
    resolution_reason: Optional[str] = None
    resolved: bool
    created_at: datetime
    related_requirement_ids: List[int] = []

    class Config:
        from_attributes = True


class FindingUpdate(BaseModel):
    status: Optional[str] = None
    resolved: Optional[bool] = None
    priority: Optional[str] = None
    user_notes: Optional[str] = None
    resolution_reason: Optional[str] = None


# --- Risk ---
class RiskResponse(BaseModel):
    id: int
    external_id: str
    description: str
    category: str
    likelihood: int
    impact: int
    severity: str
    priority: Optional[str] = "p3"
    evidence: Optional[Dict[str, Any]]
    mitigation: Optional[str]
    resolution_status: Optional[str] = "open"
    user_notes: Optional[str]
    created_at: datetime
    related_requirement_ids: List[int] = []

    class Config:
        from_attributes = True


class RiskUpdate(BaseModel):
    resolution_status: Optional[str] = None
    priority: Optional[str] = None
    user_notes: Optional[str] = None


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
    conflicts_found: int = 0
    dependencies_found: int = 0
    duplicates_found: int = 0
    avg_quality_score: float = 0
    analysis_method: Optional[str] = "rule"
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


# --- Relationships ---
class RelationshipResponse(BaseModel):
    id: int
    source_id: int
    target_id: int
    source_external_id: Optional[str] = None
    target_external_id: Optional[str] = None
    source_statement: Optional[str] = None
    target_statement: Optional[str] = None
    rel_type: str
    confidence: float
    explanation: Optional[str]
    evidence: Optional[Dict[str, Any]]
    status: str
    analysis_method: Optional[str] = "rule"

    class Config:
        from_attributes = True


class RelationshipUpdate(BaseModel):
    status: Optional[str] = None
    rel_type: Optional[str] = None


# --- Quality ---
class QualitySummary(BaseModel):
    project_score: float
    requirement_count: int
    dimensions: Dict[str, float]
    by_category: List[Dict[str, Any]]
    lowest: List[Dict[str, Any]]
    weaknesses: List[Dict[str, Any]]
    recommendations: List[Dict[str, Any]]
    methodology: str


# --- Comparison ---
class AnalysisComparison(BaseModel):
    from_session: Optional[Dict[str, Any]] = None
    to_session: Optional[Dict[str, Any]] = None
    newly_identified: List[Dict[str, Any]]
    modified: List[Dict[str, Any]]
    removed: List[Dict[str, Any]]
    resolved_issues: List[Dict[str, Any]]
    new_issues: List[Dict[str, Any]]
    new_conflicts: List[Dict[str, Any]]
    quality_change: Dict[str, Any]
    risk_changes: List[Dict[str, Any]]
    message: Optional[str] = None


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
    resolved_findings: int = 0
    open_risks: int = 0
    avg_quality_score: float = 0
    recent_projects: List[ProjectResponse] = []


# --- AI Assistant ---
class ChatMessage(BaseModel):
    message: str


class ChatSource(BaseModel):
    type: str
    id: Optional[str] = None
    label: str
    detail: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]] = []
    is_confident: bool = True
    method: str = "rule"


# --- Graph ---
class GraphNode(BaseModel):
    id: str
    type: str  # document, requirement, ambiguity, contradiction, missing, risk
    label: str
    data: Dict[str, Any] = {}


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    type: str
    label: Optional[str] = None
    confidence: Optional[float] = None
    evidence: Optional[Dict[str, Any]] = None


class GraphData(BaseModel):
    nodes: List[GraphNode]
    edges: List[GraphEdge]


class AIStatusResponse(BaseModel):
    enabled: bool
    provider: str
    model: str


class ChatHistoryItem(BaseModel):
    id: int
    role: str
    content: str
    sources: Optional[List[Dict[str, Any]]] = None
    method: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
