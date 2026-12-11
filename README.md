<<<<<<< HEAD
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
=======

<div align="center">

# 🧠 SPECWISE

### Turn Complex Specifications Into Engineering Clarity

**Understand requirements. Detect risks. Build with confidence.**

<p>
  <a href="https://github.com/VetrivelRavichandiran/SPECWISE">
    <img src="https://img.shields.io/badge/PROJECT-SPECWISE-6C63FF?style=for-the-badge&logo=github&logoColor=white" alt="SPECWISE">
  </a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React">
  <img src="https://img.shields.io/badge/TypeScript-5-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript">
</p>

<p>
  <img src="https://img.shields.io/badge/Tests-32%2F32%20passing-2ea44f?style=flat-square" alt="Tests">
  <img src="https://img.shields.io/badge/License-MIT-blue?style=flat-square" alt="MIT License">
  <img src="https://img.shields.io/badge/AI-Evidence--grounded-8B5CF6?style=flat-square" alt="Evidence grounded AI">
</p>

**From raw project documents to traceable, actionable engineering intelligence.**

</div>

## 🌐 Live Deployment
>>>>>>> bd868d24e56bafb270968a3f4c50fb77d7e8c6a2

SPECWISE is deployed and accessible online.

| Component | Live URL |
|---|---|
| **Live application** | https://specwise-flax.vercel.app/ |
| **Backend API** | https://specwise-d014.onrender.com/ |
| **Interactive API documentation** | https://specwise-d014.onrender.com/docs |
| **Source code** | https://github.com/VetrivelRavichandiran/SPECWISE |

**Deployment architecture**
- **Frontend:** React + TypeScript application deployed on Vercel.
- **Backend:** FastAPI application deployed on Render.
- **Database:** Neon-hosted PostgreSQL for the deployed application.
- **API communication:** The frontend communicates with the backend through the deployed REST API.

> The live application and API are hosted separately. The API documentation link opens the FastAPI Swagger UI, where available endpoints can be explored.

---

## 🔎 Overview

Software projects rarely fail because teams cannot write code. They often fail because the requirements were unclear, incomplete, contradictory, or misunderstood long before implementation began.

**SPECWISE** is an AI-powered requirement intelligence platform that helps teams inspect project specifications before development starts. It transforms uploaded documentation into structured requirements, highlights uncertainty and risk, and connects every finding back to its supporting evidence.

Instead of leaving teams with a document full of assumptions, SPECWISE provides a structured view of:

- What the system is expected to do.
- Which requirements are vague or conflicting.
- What important requirements may be missing.
- Where project risks may emerge.
- Which source evidence supports each finding.

> **Core idea:** Make requirements easier to understand, validate, discuss, and act on — before they become expensive implementation problems.

---

## ✨ What SPECWISE Can Do

<table>
<tr>
<td width="50%" valign="top">

### 📄 Document intelligence
- Upload PDF, DOCX, TXT, and Markdown files.
- Extract text using PyMuPDF and python-docx.
- Validate files and track processing status.

### 🤖 Requirement extraction
- Generate structured requirements with unique IDs.
- Classify requirements by category and priority.
- Include confidence scores and source references.

### ⚠️ Ambiguity detection
- Identify vague expressions such as "fast", "user-friendly", and "multiple".
- Explain why wording may be unclear.
- Suggest clarifications and possible consequences.

</td>
<td width="50%" valign="top">

### 🔀 Contradiction detection
- Identify potentially conflicting requirement pairs.
- Explain the conflict.
- Suggest practical resolution directions.

### 🕳️ Missing requirement analysis
- Inspect common coverage areas such as security, recovery, scalability, accessibility, and logging.
- Highlight potential gaps.
- Suggest requirement statements and priorities.

### 🛡️ Risk intelligence
- Assess likelihood and impact.
- Visualize findings in an interactive 5×5 risk matrix.
- Provide mitigation recommendations.

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🕸️ Evidence graph
- Explore relationships between documents, requirements, findings, and risks.
- Navigate an interactive React Flow graph.
- Trace recommendations back to source material.

</td>
<td width="50%" valign="top">

### 📊 Reports & AI assistant
- Export analysis as a PDF report.
- Review requirements, findings, risks, and recommendations.
- Ask project-specific questions through an evidence-grounded chat interface.
- Use a graceful fallback when an API key is not configured.

</td>
</tr>
</table>

---

## 🔄 How It Works

The analysis journey is designed to move from source material to reviewable engineering decisions.

```mermaid
flowchart TD
    A["📁 Upload project documents"] --> B["📑 Extract and validate text"]
    B --> C["🧠 Analyze specification"]
    C --> D["📋 Extract structured requirements"]
    C --> E["⚠️ Detect ambiguities"]
    C --> F["🔀 Detect contradictions"]
    C --> G["🕳️ Identify missing requirements"]
    D --> H["🛡️ Assess project risks"]
    E --> H
    F --> H
    G --> H
    H --> I["🕸️ Build evidence graph"]
    I --> J["📊 Explore dashboard and findings"]
    J --> K["📄 Export PDF report"]
    J --> L["💬 Ask the AI assistant"]
```

### The result

A project specification becomes a navigable collection of requirements, findings, risks, evidence, and recommendations — rather than a static document that must be interpreted manually.

---

## 🏗️ System Architecture

SPECWISE uses a React and TypeScript frontend backed by a FastAPI service. The backend manages authentication, project data, document processing, analysis services, and report generation.

```mermaid
flowchart TB
    U(["👤 User"])
    subgraph FRONTEND["Frontend · React 18 + TypeScript"]
        UI["Application UI"]
        AUTHUI["Authentication & project views"]
        GRAPH["Evidence graph · React Flow"]
        CHAT["AI assistant interface"]
        UI --> AUTHUI
        UI --> GRAPH
        UI --> CHAT
    end

    subgraph API["Backend · FastAPI + Python 3.11+"]
        ROUTES["REST API routes"]
        AUTH["Auth & access control"]
        DOCS["Document processing"]
        ANALYSIS["Requirement analysis services"]
        RISK["Risk assessment"]
        REPORT["PDF report generator"]
        ROUTES --> AUTH
        ROUTES --> DOCS
        ROUTES --> ANALYSIS
        ANALYSIS --> RISK
        ROUTES --> REPORT
    end

    subgraph DATA["Persistence & integrations"]
        DB[("SQLite / SQLAlchemy")]
        FILES[("Uploaded documents & reports")]
        LLM["Configurable OpenAI API"]
    end

    U --> UI
    AUTHUI --> ROUTES
    GRAPH --> ROUTES
    CHAT --> ROUTES
    AUTH --> DB
    DOCS --> FILES
    ANALYSIS --> DB
    ANALYSIS -. optional AI .-> LLM
    REPORT --> FILES
```

### Architecture at a glance

| Layer | Responsibility |
|---|---|
| Frontend | User experience, project views, interactive graph, and chat |
| API | REST endpoints and request orchestration |
| Authentication | JWT-based sessions and user-level access control |
| Document services | File validation, text extraction, and document handling |
| Analysis services | Requirement extraction and quality analysis |
| Risk services | Likelihood/impact assessment and mitigation suggestions |
| Persistence | SQLAlchemy models with SQLite by default |
| Reporting | PDF report generation with ReportLab |
| AI integration | Configurable OpenAI API with rule-based fallback |

---

## 🕸️ Evidence Traceability

A key design goal is to make analysis findings reviewable. The evidence graph helps users explore how source documents connect to requirements, detected issues, and risks.

```mermaid
flowchart LR
    DOC["📄 Source document"]
    REQ["📌 Requirement"]
    FIND["🔍 Analysis finding"]
    RISK["🛡️ Project risk"]
    ACTION["✅ Suggested action"]

    DOC -->|"supports"| REQ
    REQ -->|"reviewed by"| FIND
    FIND -->|"may contribute to"| RISK
    RISK -->|"address with"| ACTION

    style DOC fill:#172554,stroke:#60A5FA,color:#fff
    style REQ fill:#312E81,stroke:#A5B4FC,color:#fff
    style FIND fill:#713F12,stroke:#FBBF24,color:#fff
    style RISK fill:#7F1D1D,stroke:#FCA5A5,color:#fff
    style ACTION fill:#14532D,stroke:#86EFAC,color:#fff
```

The interactive graph in the application is powered by **React Flow**, supporting zooming, panning, and relationship exploration.

---

## 🧰 Technology Stack

| Area | Technologies |
|---|---|
| Frontend | React 18, TypeScript 5, Vite, Tailwind CSS |
| UI & visualization | React Flow, Framer Motion, Lucide Icons |
| Data fetching | TanStack Query |
| Backend | Python 3.11+, FastAPI |
| Validation & ORM | Pydantic v2, SQLAlchemy 2.0 |
| Document processing | PyMuPDF, python-docx |
| AI | OpenAI API (configurable), rule-based fallback |
| Database | SQLite (PostgreSQL-compatible through SQLAlchemy) |
| Authentication | JWT (`python-jose`), bcrypt |
| PDF reports | ReportLab |
| Testing | Pytest and integration test suite |

---

## 🚀 Getting Started

### Prerequisites

Make sure the following are installed:

- Python 3.11 or later
- Node.js 18 or later
- npm (or yarn)
- Git

### 1. Clone the repository

```bash
git clone https://github.com/VetrivelRavichandiran/SPECWISE.git
cd SPECWISE
```

### 2. Configure the backend

```bash
cd backend

# Create a virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Optional: configure AI features
cp .env.example .env
# Add your OPENAI_API_KEY to the .env file if you want to use the OpenAI integration.
```

Start the API:

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend: `http://localhost:8000`  
Interactive API documentation: `http://localhost:8000/docs`

### 3. Configure the frontend

Open another terminal from the repository root:

```bash
cd frontend
npm install
npm run dev
```

Frontend: `http://localhost:5173`

### 4. Launch SPECWISE

Open `http://localhost:5173` in your browser, create an account, and start a project.

---

## 🗂️ Project Structure

```text
SPECWISE/
├── backend/
│   ├── app/
<<<<<<< HEAD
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
=======
│   │   ├── api/              # API route handlers
│   │   ├── core/             # Configuration, database, security
│   │   ├── models/            # SQLAlchemy models
│   │   ├── schemas/           # Pydantic schemas
│   │   ├── services/          # Document, AI, and analysis logic
│   │   └── main.py            # FastAPI application entry point
│   ├── uploads/               # Uploaded files and generated reports
│   ├── requirements.txt
│   ├── test_api.py            # Integration test suite
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── components/        # Shared UI components and layout
│   │   ├── context/           # Authentication context
│   │   ├── lib/               # Utilities
│   │   ├── pages/             # Application pages
│   │   ├── services/          # API client
│   │   ├── App.tsx            # Routing and application shell
│   │   └── index.css          # Global styles
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   └── tsconfig.json
│
└── README.md
```

---

## 🧪 Testing & Quality

The repository's documented integration test run reports **32/32 tests passing**.

Run the suite:

```bash
cd backend
python test_api.py
```

The test coverage described for the project includes:

- User registration and login.
- Project create, read, update, and delete operations.
- Document upload and processing.
- Full analysis pipeline: requirements, ambiguities, contradictions, missing requirements, and risks.
- Evidence graph generation.
- PDF report generation and download.
- User data isolation.
- Rejection of invalid login attempts.

---

## 🌐 API Overview

The backend exposes REST endpoints for authentication, project management, document handling, and analysis.

### Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/auth/register` | Register a user |
| `POST` | `/api/auth/login` | Authenticate and receive a JWT |
| `GET` | `/api/auth/me` | Retrieve the current user |

### Projects

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/projects` | List projects |
| `POST` | `/api/projects` | Create a project |
| `GET` | `/api/projects/{id}` | Retrieve project details |
| `PUT` | `/api/projects/{id}` | Update a project |
| `DELETE` | `/api/projects/{id}` | Delete a project |

### Documents

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/projects/{id}/documents` | List project documents |
| `POST` | `/api/projects/{id}/documents` | Upload a document |
| `GET` | `/api/projects/{id}/documents/{docId}/text` | Retrieve extracted text |
| `DELETE` | `/api/projects/{id}/documents/{docId}` | Delete a document |

### Analysis

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/projects/{id}/analyze` | Run project analysis |
| `GET` | `/api/projects/{id}/graph` | Retrieve evidence graph data |
| `POST` | `/api/projects/{id}/chat` | Ask the project AI assistant |
| `GET` | `/api/projects/{id}/ai-status` | Check AI service status |

Additional CRUD endpoints are available for requirements, findings, risks, and reports. Explore the complete interactive API reference at `http://localhost:8000/docs` while the backend is running.

---

## 🔐 Security Considerations

The project documents the following security measures:

- **Password protection:** bcrypt password hashing.
- **Authentication:** JWT-based authentication with configurable expiry.
- **Data isolation:** user-level access restrictions.
- **File validation:** file type and size checks.
- **Input validation:** Pydantic v2 schemas.
- **Database access:** SQLAlchemy ORM and parameterized queries.
- **Frontend separation:** secrets are not exposed to the frontend.
- **Cross-origin access:** configurable CORS.

For production deployments, replace development secrets, configure restrictive CORS origins, use HTTPS, and review file storage and database settings for the hosting environment.

---

## ⚙️ Environment Configuration

Configure these values in `backend/.env`:

| Variable | Required | Default | Description |
|---|---:|---|---|
| `SECRET_KEY` | Yes | Development default | JWT signing key; set a strong secret for deployment |
| `OPENAI_API_KEY` | No | Empty | Enables OpenAI-powered features |
| `OPENAI_MODEL` | No | `gpt-4o-mini` | Model used by the OpenAI integration |
| `DATABASE_URL` | No | `sqlite:///./specwise.db` | SQLAlchemy database URL |
| `MAX_FILE_SIZE` | No | `10485760` | Maximum upload size in bytes (10 MB) |

Do not commit real API keys, credentials, or production secrets to version control.

---

## ☁️ Deployment Guide

SPECWISE is currently deployed with a separately hosted frontend, backend, and managed database:

- **Frontend hosting:** Vercel — https://specwise-flax.vercel.app/
- **Backend hosting:** Render — https://specwise-d014.onrender.com/
- **API documentation:** https://specwise-d014.onrender.com/docs
- **Production database:** Neon PostgreSQL

The following steps describe the deployment configuration and can also be used when creating another deployment.

### Backend

The production FastAPI backend is hosted on Render. Other compatible platforms can also be used for a separate deployment.

1. Push the repository to GitHub.
2. Create a service connected to the repository.
3. Configure the required environment variables.
4. Install backend dependencies.
5. Start the application with Uvicorn.

Example start command:

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### Frontend
>>>>>>> bd868d24e56bafb270968a3f4c50fb77d7e8c6a2

Vercel or Netlify can host the frontend.

<<<<<<< HEAD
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
=======
| Setting | Value |
|---|---|
| Root directory | `frontend` |
| Build command | `npm run build` |
| Output directory | `dist` |

Configure the frontend's API connection or hosting proxy to point to the deployed backend URL.

### Database

The deployed application uses **Neon PostgreSQL** as its managed database. The project also documents SQLite as the default local-development configuration. Set `DATABASE_URL` to the appropriate database connection string for the environment.

Uploaded files and generated reports should use persistent storage in production; do not rely on an ephemeral application filesystem for long-term file retention.

---

## 🧭 Product Workflow

```mermaid
sequenceDiagram
    actor User
    participant Web as React Frontend
    participant API as FastAPI Backend
    participant Docs as Document Service
    participant Engine as Analysis Services
    participant Store as Database / File Storage

    User->>Web: Create project and upload specification
    Web->>API: Send document request
    API->>Docs: Validate and extract text
    Docs->>Store: Store document and metadata
    User->>Web: Start analysis
    Web->>API: Request project analysis
    API->>Engine: Analyze extracted specification
    Engine->>Store: Persist requirements and findings
    API-->>Web: Return analysis results
    Web-->>User: Display findings and evidence graph
    User->>Web: Request PDF report
    Web->>API: Generate report
    API->>Store: Save generated PDF
    API-->>Web: Return report download
```

---

## 🤝 Contributing

Contributions, bug reports, and thoughtful feature suggestions are welcome.

1. Fork the repository.
2. Create a feature branch: `git checkout -b feature/your-feature`.
3. Commit your changes: `git commit -m "Add your feature"`.
4. Push the branch: `git push origin feature/your-feature`.
5. Open a Pull Request with a clear description of the change.

---

## 🗺️ Potential Areas for Improvement

Ideas for future development — not claims of currently implemented features:

- More configurable requirement-quality rules.
- Additional document formats and richer extraction.
- More granular evidence confidence and review workflows.
- Team collaboration and review comments.
- Expanded analytics and project comparison.
- Additional export formats and integrations.

---

## 📄 License

Distributed under the **MIT License**. See the [`LICENSE`](LICENSE) file for details.

---

## 🙌 Acknowledgments

- Inspired by modern SaaS product experiences such as Linear, Vercel, Stripe, and Notion.
- Built with the open-source Python and JavaScript ecosystems.
- AI analysis is powered by a configurable OpenAI integration, with a rule-based fallback.

---

## 📬 Connect

**VetrivelRavichandiran**  
[GitHub Profile](https://github.com/VetrivelRavichandiran)

**Repository:** [github.com/VetrivelRavichandiran/SPECWISE](https://github.com/VetrivelRavichandiran/SPECWISE)

<div align="center">

---

### Make every requirement clearer. Make every engineering decision stronger.

**⭐ If SPECWISE is useful to you, consider giving the repository a star.**

*Built with ❤️ for better requirements engineering.*

</div>
>>>>>>> bd868d24e56bafb270968a3f4c50fb77d7e8c6a2
