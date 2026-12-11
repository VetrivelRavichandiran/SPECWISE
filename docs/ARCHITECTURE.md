# SPECWISE Architecture

## Overview

SPECWISE is a single-page React application with a FastAPI backend and a
relational database. It turns specification documents into requirements,
evidence, findings, relationships, quality scores, risks and reports.

```
Browser (React + Vite)
        |
        |  JSON over HTTPS, JWT in Authorization header
        v
FastAPI (/api/*)
        |
        +-- SQLAlchemy ORM ----> SQLite (development) / PostgreSQL (production)
        |
        +-- Document service -> PyMuPDF, python-docx, text reader
        |
        +-- Requirement service -> rule-based sentence extraction
        |
        +-- Quality service -> explainable heuristic scores
        |
        +-- Relationship service -> conflicts, duplicates, dependencies, impact
        |
        +-- Assistant service -> grounded retrieval, optional LLM
        |
        +-- Report service -> ReportLab PDF
```

## Analysis pipeline

1. **Upload and extract.** The document service validates type and size, stores
   the file under a UUID name, and extracts text. PDF text keeps
   `--- Page N ---` markers. DOCX and TXT have no reliable page numbers, so the
   page is stored as unavailable instead of being invented.
2. **Requirement extraction.** The rule engine walks each page, groups lines
   into paragraphs, and splits paragraphs into sentences. A sentence becomes a
   requirement only when it has an obligation keyword. The exact sentence is
   stored as evidence. Optional model output is accepted only when its quote is
   found in the document.
3. **Quality scoring.** Six dimensions are scored with deterministic rules:
   clarity, completeness, testability, consistency (terminology variants across
   the project), traceability (document, quote, page), and measurability. The
   weighted total is stored on the requirement with the list of issues.
4. **Relationship detection.** Every pair of requirements is compared:
   - numeric constraints in the same unit family and shared context (for
     example `within 100 ms` versus `at least 200 ms`);
   - opposite polarity with near-identical context;
   - duplicate wording, excluding cases with different numeric limits or
     opposite polarity;
   - dependency phrases matched to another requirement's subject;
   - terminology variants, refinement and implementation phrases.
   Every relationship stores both quotes, a confidence score, an explanation,
   and a review status.
5. **Findings.** Ambiguity and completeness findings link the affected
   requirement and its exact evidence. Conflict and duplicate findings link both
   requirements. Coverage gaps are project-level and quote no source text.
6. **Risks.** Risks are generated from detected conflicts, weak requirements,
   coverage gaps, duplicates and dependency concentration. Each risk stores
   likelihood, impact, severity, mitigation and linked requirements.
7. **Snapshot and comparison.** Each completed analysis stores a JSON snapshot.
   The next run replaces the current requirement/finding/risk set but keeps the
   session and snapshot, so two runs can be compared.
8. **Report.** The PDF is generated from the same stored data, including the
   quality method and analysis limitations.

## Data model

- `users` -> `projects`
- `projects` -> `documents`, `requirements`, `findings`, `risks`,
  `analysis_sessions`, `requirement_relationships`, `issue_events`, `reports`,
  `chat_messages`
- many-to-many: findings/risks <-> requirements
- `requirements` -> `documents` (nullable source) and `analysis_sessions`
- `requirement_relationships` -> source and target requirements
- `issue_events` is an audit trail for finding, risk and relationship changes.

## Migration strategy

New tables are created with `Base.metadata.create_all`. New columns are added
by `app.core.migrations.run_migrations()` at startup. The runner uses
`ALTER TABLE ... ADD COLUMN` and skips columns that exist. It never drops a
table or a column. For destructive changes, add Alembic before changing the
models.

## Evidence guarantees

- Page numbers are stored only when a page marker was present.
- Model-produced quotes are checked against the document. If a quote is not
  found, the evidence and page are set to unavailable and the requirement is
  marked `llm-unverified`.
- Coverage-gap findings use project-wide scope and do not show a fabricated
  quote.
- Quality scores are labelled as heuristics in the UI and in reports.

## Failure modes

- No AI key: extraction, analysis and the assistant use deterministic rules.
- AI timeout or invalid JSON: the service retries once, then falls back.
- Unsupported, empty or corrupt document: upload is rejected or the document is
  marked `failed` with an error message.
- Backend cold start: the frontend shows request errors instead of false success.
