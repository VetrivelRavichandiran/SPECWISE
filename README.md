<<<<<<< HEAD
# SPECWISE — AI-Powered Requirement Intelligence Platform

> Understand Requirements. Detect Risks. Build With Confidence.

SPECWISE is an intelligent requirement analysis platform that transforms complex project specifications and documentation into structured, actionable, evidence-backed engineering intelligence.

## Features

### Core Modules
- **Document Intelligence** — Upload PDF, DOCX, TXT, and Markdown files with automatic text extraction
- **AI Requirement Extraction** — Extract structured requirements with categories, priorities, confidence scores, and source evidence
- **Ambiguity Detection** — Identify vague and subjective language that could lead to misinterpretation
- **Contradiction Detection** — Find conflicting requirements before they become costly problems
- **Missing Requirement Analysis** — Discover gaps in authentication, security, error handling, and more
- **Risk Intelligence** — Generate structured risk assessments with likelihood, impact, and mitigation strategies
- **Evidence Graph** — Interactive relationship graph connecting requirements, documents, findings, and risks
- **Intelligence Reports** — Professional PDF report export with full analysis results
- **AI Assistant** — Ask questions about your project's requirements and analysis results

### Premium UI/UX
- Dark and light theme support
- Responsive design for all screen sizes
- Smooth animations and transitions
- Professional enterprise-grade interface

## Tech Stack

### Backend
- **Python 3.11** with **FastAPI**
- **SQLAlchemy 2.0** ORM with SQLite (PostgreSQL-compatible)
- **Pydantic v2** for data validation
- **PyMuPDF** for PDF text extraction
- **python-docx** for DOCX text extraction
- **bcrypt** for secure password hashing
- **python-jose** for JWT authentication
- **ReportLab** for PDF report generation
- **OpenAI API** integration (configurable, with graceful fallback)

### Frontend
- **React 18** with **TypeScript**
- **Vite** for build tooling
- **Tailwind CSS** with custom design system
- **React Router v6** for routing
- **TanStack Query** for data fetching
- **React Flow** for evidence graph visualization
- **Framer Motion** for animations
- **Lucide React** for icons

## Project Structure

```
specwise/
├── backend/
│   ├── app/
│   │   ├── api/           # API route handlers
│   │   ├── core/          # Configuration, database, security
│   │   ├── models/        # SQLAlchemy database models
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # Business logic services
│   │   └── main.py        # FastAPI application entry
│   ├── uploads/           # Uploaded documents and reports
│   ├── requirements.txt   # Python dependencies
│   └── test_api.py        # Integration test suite
├── frontend/
│   ├── src/
│   │   ├── components/    # Reusable UI components
│   │   ├── context/       # React context (auth)
│   │   ├── lib/           # Utility functions
│   │   ├── pages/         # Page components
│   │   ├── services/      # API client
│   │   ├── App.tsx        # Main app with routing
│   │   └── index.css      # Global styles
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   └── tsconfig.json
└── README.md
```

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- npm or yarn

### Backend Setup

```bash
cd backend

# Install dependencies
pip3 install -r requirements.txt

# Configure environment (optional for AI features)
cp .env.example .env
# Edit .env and add OPENAI_API_KEY for AI features

# Start the backend server
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The backend will be available at `http://localhost:8000`. API docs at `http://localhost:8000/docs`.

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start the dev server (proxies /api to backend)
npm run dev
```

The frontend will be available at `http://localhost:5173`.

### Production Build

```bash
# Backend
cd backend
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# Frontend
cd frontend
npm run build
# Serve the dist/ folder with any static file server
```

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SECRET_KEY` | Yes | (dev default) | JWT signing key |
| `OPENAI_API_KEY` | No | (empty) | OpenAI API key for AI features |
| `OPENAI_MODEL` | No | `gpt-4o-mini` | OpenAI model to use |
| `DATABASE_URL` | No | `sqlite:///./specwise.db` | Database connection string |
| `MAX_FILE_SIZE` | No | `10485760` | Max upload size in bytes (10MB) |
| `CORS_ORIGINS` | No | localhost:5173 | Allowed CORS origins |

## API Endpoints

### Authentication
- `POST /api/auth/register` — Register a new user
- `POST /api/auth/login` — Login and get JWT token
- `GET /api/auth/me` — Get current user

### Projects
- `GET /api/projects` — List all projects
- `POST /api/projects` — Create a project
- `GET /api/projects/{id}` — Get project details
- `PUT /api/projects/{id}` — Update project
- `DELETE /api/projects/{id}` — Delete project

### Documents
- `GET /api/projects/{id}/documents` — List documents
- `POST /api/projects/{id}/documents` — Upload document
- `GET /api/projects/{id}/documents/{docId}` — Get document
- `GET /api/projects/{id}/documents/{docId}/text` — Get extracted text
- `DELETE /api/projects/{id}/documents/{docId}` — Delete document

### Analysis
- `POST /api/projects/{id}/analyze` — Run full analysis
- `GET /api/projects/{id}/analysis/latest` — Get latest analysis session
- `GET /api/projects/{id}/graph` — Get evidence graph data
- `POST /api/projects/{id}/chat` — AI assistant chat
- `GET /api/projects/{id}/ai-status` — Get AI service status

### Requirements
- `GET /api/projects/{id}/requirements` — List requirements
- `POST /api/projects/{id}/requirements` — Create requirement
- `PUT /api/projects/{id}/requirements/{id}` — Update requirement
- `DELETE /api/projects/{id}/requirements/{id}` — Delete requirement

### Findings
- `GET /api/projects/{id}/findings` — List findings
- `GET /api/projects/{id}/findings/summary` — Get findings summary
- `PUT /api/projects/{id}/findings/{id}` — Update finding
- `GET /api/projects/{id}/findings/{id}` — Get finding details

### Risks
- `GET /api/projects/{id}/risks` — List risks
- `GET /api/projects/{id}/risks/matrix` — Get risk matrix
- `GET /api/projects/{id}/risks/summary` — Get risks summary
- `PUT /api/projects/{id}/risks/{id}` — Update risk
- `GET /api/projects/{id}/risks/{id}` — Get risk details

### Reports
- `GET /api/projects/{id}/reports` — List reports
- `POST /api/projects/{id}/reports` — Generate report
- `GET /api/projects/{id}/reports/{id}` — Get report details
- `GET /api/projects/{id}/reports/{id}/download` — Download PDF

### Dashboard
- `GET /api/dashboard` — Get dashboard statistics

## Testing

Run the integration test suite:

```bash
cd backend
python3 test_api.py
```

This tests all major workflows: registration, project creation, document upload, analysis, requirements, findings, risks, evidence graph, reports, data isolation, and security.

## Security

- Secure password hashing with bcrypt
- JWT-based authentication with configurable expiry
- User-level data isolation (users can only access their own data)
- File type and size validation
- Input validation with Pydantic
- CORS configuration
- No secrets exposed to the frontend
- Parameterized SQL queries (SQLAlchemy ORM)

## Deployment

### Backend (Render/Heroku)
1. Push code to GitHub
2. Connect to Render/Heroku
3. Set environment variables
4. Deploy — the app auto-starts via uvicorn

### Frontend (Vercel/Netlify)
1. Push code to GitHub
2. Connect to Vercel/Netlify
3. Set build command: `npm run build`
4. Set output directory: `dist`
5. Configure API proxy to backend URL

### Database
- SQLite works for development and small deployments
- For production, set `DATABASE_URL` to a PostgreSQL connection string

## Known Limitations

1. **AI features require API key** — Without `OPENAI_API_KEY`, the app runs with rule-based fallback analysis
2. **Single-file SQLite** — For high-traffic production, use PostgreSQL
3. **Document size limit** — Currently 10MB per file
4. **English-first** — Analysis is optimized for English documents

## License

Proprietary — SPECWISE

## Contact

For questions or support, please refer to the project documentation or contact the development team.
=======
# SPECWISE
SPECWISE is an AI-powered requirement intelligence platform that transforms project specifications into structured, evidence-backed engineering intelligence. Detect ambiguities, contradictions, missing requirements, and risks before implementation begins. Built with FastAPI + React + TypeScript.
>>>>>>> d26fc22a0e1b9878b1c6a941dc6db86189ba89d3
