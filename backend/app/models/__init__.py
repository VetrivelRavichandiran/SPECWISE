"""SPECWISE Database Models"""
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, Boolean,
    Float, JSON, Table, Enum as SQLEnum, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func
import enum
from datetime import datetime

Base = declarative_base()


# --- Enums ---
class FindingType(str, enum.Enum):
    AMBIGUITY = "ambiguity"
    CONTRADICTION = "contradiction"
    MISSING = "missing"


class Severity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RequirementCategory(str, enum.Enum):
    FUNCTIONAL = "functional"
    NON_FUNCTIONAL = "non-functional"
    PERFORMANCE = "performance"
    SECURITY = "security"
    RELIABILITY = "reliability"
    USABILITY = "usability"
    TECHNICAL = "technical"
    BUSINESS = "business"
    COMPLIANCE = "compliance"


class RequirementPriority(str, enum.Enum):
    P1 = "p1"  # Critical
    P2 = "p2"  # High
    P3 = "p3"  # Medium
    P4 = "p4"  # Low


class RequirementStatus(str, enum.Enum):
    EXTRACTED = "extracted"
    CONFIRMED = "confirmed"
    REVIEWED = "reviewed"
    REJECTED = "rejected"


class DocumentStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


# --- Association Tables ---
finding_related_requirements = Table(
    "finding_related_requirements",
    Base.metadata,
    Column("finding_id", Integer, ForeignKey("findings.id", ondelete="CASCADE"), primary_key=True),
    Column("requirement_id", Integer, ForeignKey("requirements.id", ondelete="CASCADE"), primary_key=True),
)

risk_related_requirements = Table(
    "risk_related_requirements",
    Base.metadata,
    Column("risk_id", Integer, ForeignKey("risks.id", ondelete="CASCADE"), primary_key=True),
    Column("requirement_id", Integer, ForeignKey("requirements.id", ondelete="CASCADE"), primary_key=True),
)

graph_relationships = Table(
    "graph_relationships",
    Base.metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("source_type", String(50), nullable=False),
    Column("source_id", Integer, nullable=False),
    Column("target_type", String(50), nullable=False),
    Column("target_id", Integer, nullable=False),
    Column("relationship_type", String(50), nullable=False),
    Column("project_id", Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
)


# --- Models ---
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
    is_active = Column(Boolean, default=True)

    projects = relationship("Project", back_populates="owner", cascade="all, delete-orphan")


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    owner = relationship("User", back_populates="projects")
    documents = relationship("Document", back_populates="project", cascade="all, delete-orphan")
    requirements = relationship("Requirement", back_populates="project", cascade="all, delete-orphan")
    findings = relationship("Finding", back_populates="project", cascade="all, delete-orphan")
    risks = relationship("Risk", back_populates="project", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="project", cascade="all, delete-orphan")
    analysis_sessions = relationship("AnalysisSession", back_populates="project", cascade="all, delete-orphan")
    req_relationships = relationship("RequirementRelationship", back_populates="project", cascade="all, delete-orphan")
    issue_events = relationship("IssueEvent", back_populates="project", cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_type = Column(String(20), nullable=False)  # pdf, docx, txt, md
    file_size = Column(Integer, nullable=False)
    storage_path = Column(String(512), nullable=False)
    version = Column(Integer, default=1)
    status = Column(SQLEnum(DocumentStatus), default=DocumentStatus.UPLOADED)
    extracted_text = Column(Text, nullable=True)
    page_count = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    processed_at = Column(DateTime, nullable=True)

    project = relationship("Project", back_populates="documents")
    requirements = relationship("Requirement", back_populates="source_document")

    __table_args__ = (
        Index("ix_documents_project", "project_id"),
    )


class Requirement(Base):
    __tablename__ = "requirements"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    session_id = Column(Integer, ForeignKey("analysis_sessions.id", ondelete="SET NULL"), nullable=True)
    external_id = Column(String(50), unique=True, nullable=False)  # REQ-001, etc.
    statement = Column(Text, nullable=False)
    category = Column(SQLEnum(RequirementCategory), nullable=False)
    priority = Column(SQLEnum(RequirementPriority), default=RequirementPriority.P3)
    requirement_type = Column(String(50), nullable=True)
    status = Column(SQLEnum(RequirementStatus), default=RequirementStatus.EXTRACTED)
    confidence = Column(Float, default=0.8)
    source_page = Column(String(50), nullable=True)
    page_number = Column(Integer, nullable=True)
    source_location = Column(String(255), nullable=True)
    evidence = Column(Text, nullable=True)
    analysis_method = Column(String(20), default="rule")
    # Quality scores (0-100, heuristic)
    quality_score = Column(Float, default=0.0)
    clarity_score = Column(Float, default=0.0)
    completeness_score = Column(Float, default=0.0)
    testability_score = Column(Float, default=0.0)
    consistency_score = Column(Float, default=0.0)
    traceability_score = Column(Float, default=0.0)
    measurability_score = Column(Float, default=0.0)
    quality_issues = Column(JSON, nullable=True)
    user_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    project = relationship("Project", back_populates="requirements")
    source_document = relationship("Document", back_populates="requirements")
    related_findings = relationship(
        "Finding",
        secondary="finding_related_requirements",
        back_populates="related_requirements"
    )
    related_risks = relationship(
        "Risk",
        secondary="risk_related_requirements",
        back_populates="related_requirements"
    )

    __table_args__ = (
        Index("ix_requirements_project", "project_id"),
        Index("ix_requirements_session", "session_id"),
    )


class AnalysisSession(Base):
    __tablename__ = "analysis_sessions"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(20), default="pending")  # pending, running, completed, failed
    started_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime, nullable=True)
    requirements_extracted = Column(Integer, default=0)
    ambiguities_found = Column(Integer, default=0)
    contradictions_found = Column(Integer, default=0)
    missing_found = Column(Integer, default=0)
    risks_identified = Column(Integer, default=0)
    conflicts_found = Column(Integer, default=0)
    dependencies_found = Column(Integer, default=0)
    duplicates_found = Column(Integer, default=0)
    avg_quality_score = Column(Float, default=0)
    analysis_method = Column(String(20), default="rule")
    snapshot = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)

    project = relationship("Project", back_populates="analysis_sessions")

    __table_args__ = (
        Index("ix_sessions_project", "project_id"),
    )


class Finding(Base):
    __tablename__ = "findings"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    session_id = Column(Integer, ForeignKey("analysis_sessions.id", ondelete="SET NULL"), nullable=True)
    finding_type = Column(SQLEnum(FindingType), nullable=False)
    subtype = Column(String(50), nullable=True)
    external_id = Column(String(50), nullable=False)  # AMB-001, CON-001, MIS-001
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    severity = Column(SQLEnum(Severity), nullable=False)
    priority = Column(String(10), default="p3")
    confidence = Column(Float, default=0.7)
    analysis_method = Column(String(20), default="rule")
    suggested_clarification = Column(Text, nullable=True)
    potential_consequences = Column(Text, nullable=True)
    recommended_resolution = Column(Text, nullable=True)
    evidence = Column(JSON, nullable=True)  # {source_doc, page, quote}
    user_notes = Column(Text, nullable=True)
    status = Column(String(20), default="open")  # open, under_review, resolved, dismissed
    resolution_reason = Column(Text, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    resolved = Column(Boolean, default=False)  # legacy flag kept in sync with status
    created_at = Column(DateTime, server_default=func.now())

    project = relationship("Project", back_populates="findings")
    session = relationship("AnalysisSession")
    related_requirements = relationship(
        "Requirement",
        secondary="finding_related_requirements",
        back_populates="related_findings"
    )

    __table_args__ = (
        Index("ix_findings_project", "project_id"),
    )


class Risk(Base):
    __tablename__ = "risks"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    session_id = Column(Integer, ForeignKey("analysis_sessions.id", ondelete="SET NULL"), nullable=True)
    external_id = Column(String(50), nullable=False)  # RSK-001
    description = Column(Text, nullable=False)
    category = Column(String(100), nullable=False)
    likelihood = Column(Integer, default=3)  # 1-5 scale
    impact = Column(Integer, default=3)  # 1-5 scale
    severity = Column(SQLEnum(Severity), nullable=False)
    evidence = Column(JSON, nullable=True)
    mitigation = Column(Text, nullable=True)
    priority = Column(String(10), default="p3")
    resolution_status = Column(String(20), default="open")  # open, mitigated, accepted, closed
    user_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    project = relationship("Project", back_populates="risks")
    session = relationship("AnalysisSession")
    related_requirements = relationship(
        "Requirement",
        secondary="risk_related_requirements",
        back_populates="related_risks"
    )

    __table_args__ = (
        Index("ix_risks_project", "project_id"),
    )


class RequirementRelationship(Base):
    """Automatically detected relationship between two requirements."""
    __tablename__ = "requirement_relationships"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    session_id = Column(Integer, ForeignKey("analysis_sessions.id", ondelete="SET NULL"), nullable=True)
    source_id = Column(Integer, ForeignKey("requirements.id", ondelete="CASCADE"), nullable=False)
    target_id = Column(Integer, ForeignKey("requirements.id", ondelete="CASCADE"), nullable=False)
    rel_type = Column(String(50), nullable=False)  # depends_on, implements, conflicts_with, duplicates, supports, refines, impacts
    confidence = Column(Float, default=0.5)
    explanation = Column(Text, nullable=True)
    evidence = Column(JSON, nullable=True)
    status = Column(String(20), default="detected")  # detected, accepted, rejected
    analysis_method = Column(String(20), default="rule")
    created_at = Column(DateTime, server_default=func.now())

    project = relationship("Project", back_populates="req_relationships")
    source = relationship("Requirement", foreign_keys=[source_id])
    target = relationship("Requirement", foreign_keys=[target_id])

    __table_args__ = (
        UniqueConstraint("source_id", "target_id", "rel_type", name="uq_relationship"),
        Index("ix_relationships_project", "project_id"),
    )


class IssueEvent(Base):
    """Audit trail for issue lifecycle changes."""
    __tablename__ = "issue_events"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    entity_type = Column(String(20), nullable=False)  # finding, risk
    entity_id = Column(Integer, nullable=False)
    action = Column(String(50), nullable=False)
    old_value = Column(String(100), nullable=True)
    new_value = Column(String(100), nullable=True)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    project = relationship("Project", back_populates="issue_events")


class ChatRecord(Base):
    """Persisted project assistant conversation."""
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)  # user, assistant
    content = Column(Text, nullable=False)
    sources = Column(JSON, nullable=True)
    method = Column(String(20), default="rule")
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("ix_chat_project", "project_id"),
    )


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    report_type = Column(String(50), default="full")  # full, summary, risk-focused
    content_json = Column(JSON, nullable=True)
    pdf_path = Column(String(512), nullable=True)
    generated_at = Column(DateTime, server_default=func.now())

    project = relationship("Project", back_populates="reports")
