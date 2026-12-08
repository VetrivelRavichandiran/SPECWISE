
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

Vercel or Netlify can host the frontend.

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
