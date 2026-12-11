# SPECWISE

**Turn complex specifications into engineering clarity.**

SPECWISE is an evidence-driven requirement intelligence platform. It extracts
individual requirements from specifications, links every requirement to its
source evidence, finds ambiguity and conflicts, scores requirement quality, and
produces a traceable PDF report.

Live project identity: frontend on Vercel, backend on Render, PostgreSQL on Neon.
The deployed instances were **not** updated by this change; the steps below show
how to deploy the current code.

## Implemented capabilities

### 1. Evidence-linked requirement analysis

- PDF, DOCX, TXT and Markdown ingestion with type and size validation.
- Page-aware text extraction. PDF pages are preserved; DOCX/TXT show
  "page unavailable" instead of an invented page number.
- Rule-based extraction that splits paragraphs into independent requirements.
- Each requirement stores: ID, statement, category, priority, type, confidence,
  source document, page (when available), exact evidence quote and analysis method.
- Optional LLM extraction. A model quote is accepted only if it is found in the
  document; otherwise evidence is marked unavailable and the requirement is
  marked unverified.
- Explainable quality scores on six dimensions: clarity, completeness,
  testability, consistency (terminology), traceability and measurability.
- Evidence-linked findings with severity, explanation, source document, page,
  quote, affected requirement, suggested correction and confidence.
- Click a requirement to see its evidence, quality breakdown, linked findings and
  relationships.

### 2. Conflict and impact analysis

- Requirement-to-requirement relationships stored in the database:
  `conflicts_with`, `duplicates`, `depends_on`, `refines`, `implements`,
  `impacts`, `supports`.
- Numeric conflicts require the same unit family and shared context. For example,
  `within 100 ms` versus `at least 200 ms` for the same operation is a conflict;
  `response within 100 ms` versus `processing within 500 ms` is not.
- Opposite behaviours (allow versus prohibit) are conflicts, not duplicates.
- Duplicate detection ignores modal wording but never calls requirements with
  different limits duplicates.
- Relationship confidence, explanation, both source quotes and review status.
- Users can accept or reject each relationship.
- Impact analysis traverses stored relationships and lists directly affected and
  downstream requirements, affected findings, affected risks and documents to
  review.
- Interactive evidence graph with zoom, pan, node selection, relationship
  inspection, type filters, severity filter, search, connected highlighting and
  links to requirements/findings/risks. Nodes and edges come from stored data.

### 3. Quality, risk and traceability reports

- Project, category and dimension quality summaries with weaknesses and specific
  improvement recommendations.
- Risks with ID, description, linked requirement, likelihood, impact, severity,
  evidence, mitigation and resolution status.
- Interactive risk matrix and risk filters.
- Finding lifecycle: open, under review, resolved, dismissed (reason required),
  priority changes and review notes. Every change is written to an audit trail.
- Risk lifecycle: open, mitigated, accepted, closed.
- Compare two analysis runs: new, modified and removed requirements, issues that
  disappeared or appeared, new conflicts, quality change and risk changes.
- Downloadable PDF report with 13 sections: project overview, documents,
  executive summary, requirement inventory, quality, ambiguity, incompleteness,
  contradictions, dependencies, risks, evidence traceability, recommendations,
  outstanding issues and limitations.
- Project assistant grounded in stored requirements, findings, risks and document
  text. It returns sources and says when the data does not contain an answer.
  With no model key it uses deterministic retrieval.
- Conversation history is stored per project.

## Tech stack

- Backend: Python 3.11+, FastAPI, SQLAlchemy 2, Pydantic v2, PyMuPDF,
  python-docx, ReportLab, bcrypt, python-jose.
- Frontend: React 18, TypeScript, Vite, Tailwind CSS, TanStack Query,
  React Flow, Lucide icons.
- Database: SQLite for development; PostgreSQL/Neon for production.

## Repository structure

```
specwise/
├── backend/
│   ├── app/
│   │   ├── api/          # auth, projects, documents, analysis, requirements,
│   │   │                 # findings, risks, relationships, quality, reports
│   │   ├── core/         # config, database, security, migrations, utils
│   │   ├── models/       # SQLAlchemy models
│   │   ├── schemas/      # Pydantic schemas
│   │   ├── services/     # extraction, quality, relationships, assistant, reports
│   │   └── main.py
│   ├── tests/            # pytest integration and PDF evidence tests
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/pages/        # dashboard, workspace, requirements, findings, conflicts,
│   │                     # quality, risks, graph, comparison, reports, assistant
│   ├── src/services/api.ts
│   ├── .env.example
│   └── package.json
├── docs/ARCHITECTURE.md
└── README.md
```

## Local setup

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # optional for local SQLite
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

API docs: `http://127.0.0.1:8000/docs`  
Health check: `http://127.0.0.1:8000/api/health`

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open `http://127.0.0.1:5173`.

## Environment variables

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `SECRET_KEY` | Production | dev value | JWT signing key. Use a long random value. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | 10080 | Token lifetime (7 days). |
| `DATABASE_URL` | Production | `sqlite:///./specwise.db` | SQLAlchemy URL. Use Neon PostgreSQL in production. |
| `UPLOAD_DIR` | No | `./uploads` | Private file storage directory. Keep it outside the web root. |
| `MAX_FILE_SIZE` | No | 10485760 | Maximum upload size in bytes. |
| `CORS_ORIGINS` | Production | localhost | Comma-separated allowed origins. |
| `FRONTEND_URL` | No | empty | Extra allowed frontend origin. |
| `ENVIRONMENT` | No | development | Set `production` on Render. |
| `OPENAI_API_KEY` | No | empty | Enables optional model assistance. The app works without it. |
| `OPENAI_MODEL` | No | `gpt-4o-mini` | Model name. |
| `OPENAI_BASE_URL` | No | OpenAI v1 | OpenAI-compatible endpoint. |
| `AI_TIMEOUT_SECONDS` | No | 45 | Request timeout. |
| `AI_MAX_RETRIES` | No | 1 | Retry count for transient failures. |
| `VITE_API_URL` (frontend) | Production | dev backend | Backend base URL including `/api`. |

Never commit `.env`. API keys stay on the backend.

## Database and migrations

- New tables are created at startup with `Base.metadata.create_all`.
- New columns are added by `app/core/migrations.py` with additive
  `ALTER TABLE ... ADD COLUMN` statements. Existing rows are kept.
- The analysis run replaces the current requirement/finding/risk set and stores a
  JSON snapshot on each completed `analysis_sessions` row. Previous sessions and
  documents remain.
- For destructive schema changes, add Alembic first. The current runner never
  drops or renames data.

## Tests

```bash
cd backend
python -m pytest tests -q
```

The suite runs against a temporary SQLite database and covers:

- health, registration, login, JWT protection, data isolation, profile/password;
- project CRUD, document upload and TXT/PDF extraction;
- requirement extraction, evidence quotes and real PDF page numbers;
- ambiguity, conflict, duplicate, dependency and coverage findings;
- relationship review, impact analysis, quality analytics;
- finding and risk lifecycle plus audit history;
- report generation and PDF download;
- grounded assistant and chat history;
- analysis run comparison and evidence graph edges;
- project deletion.

## API overview

All project routes require a Bearer token and check project ownership.

- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `PUT /api/auth/me`, `PUT /api/auth/password`
- `GET/POST /api/projects`, `GET/PUT/DELETE /api/projects/{id}`
- `GET/POST /api/projects/{id}/documents`
- `POST /api/projects/{id}/documents/{docId}/reprocess`
- `GET /api/projects/{id}/documents/{docId}/text`
- `POST /api/projects/{id}/analyze`
- `GET /api/projects/{id}/analysis/sessions`, `/analysis/latest`, `/analysis/compare`
- `GET /api/projects/{id}/requirements` with search, category, priority, quality sort
- `GET /api/projects/{id}/requirements/{reqId}`, `/relationships`, `/impact`
- `GET /api/projects/{id}/findings`, `/summary`; `PUT /findings/{id}`; `GET /findings/{id}/history`
- `GET /api/projects/{id}/relationships`, `/summary`; `PUT /relationships/{id}`
- `GET /api/projects/{id}/quality`, `/history`
- `GET /api/projects/{id}/risks`, `/matrix`, `/summary`; `PUT /risks/{id}`
- `GET /api/projects/{id}/graph`
- `POST /api/projects/{id}/chat`; `GET /chat/history`; `GET /ai-status`
- `GET/POST /api/projects/{id}/reports`; `GET /reports/{id}/download`
- `GET /api/dashboard`

FastAPI generates the complete OpenAPI document at `/docs` and `/openapi.json`.

## Security

- bcrypt password hashing; signed JWT with expiry.
- Every project, document, requirement, finding, risk, report and chat record is
  scoped to the owner. Cross-user access returns 404.
- Upload type and size validation; UUID storage names prevent path traversal.
- Files are stored under `UPLOAD_DIR`, not a public static directory.
- No API key or secret is sent to the browser.
- CORS uses configured origins; production does not allow credentials with `*`.
- Errors return safe messages; exception details are logged server-side.

## Deployment

### Backend on Render

1. Create a Web Service from this repository.
2. Root directory: `backend`.
3. Build command: `pip install -r requirements.txt`.
4. Start command: `python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
5. Set `DATABASE_URL` to the Neon connection string (with `sslmode=require`),
   `SECRET_KEY`, `ENVIRONMENT=production`, `CORS_ORIGINS` including the Vercel
   domain, and optionally `OPENAI_API_KEY`.
6. Health check path: `/api/health`.

### Frontend on Vercel

1. Import the repository. Root directory: `frontend`.
2. Build command: `npm run build`. Output directory: `dist`.
3. Set `VITE_API_URL=https://<backend-host>/api`.
4. Deploy and confirm login, upload and analysis against the Render API.

### Neon PostgreSQL

Use the pooled or direct connection string from Neon as `DATABASE_URL`. The app
creates tables and additive columns on startup. Back up the database before a
schema change.

## Known limitations

- Quality scores are heuristics, not an external standard or expert assessment.
- Conflict and dependency detection use text patterns and numeric constraints.
  Domain-specific exceptions need human review.
- DOCX and TXT files do not expose reliable page numbers, so the UI reports them
  as unavailable.
- English-first analysis.
- The deployed Vercel/Render instances are not updated by this repository change;
  deployment permission and credentials were not available here.
- No destructive migrations are included. Add Alembic before changing or
  removing existing columns.

See `docs/ARCHITECTURE.md` for the data flow and evidence guarantees.
