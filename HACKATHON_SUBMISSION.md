# 🏆 CodeAstra 2026 — Hackathon Submission

## Project: SPECWISE

**AI-Powered Requirement Intelligence Platform**

> Understand Requirements. Detect Risks. Build With Confidence.

---

## 📋 Submission Overview

| Field | Value |
|-------|-------|
| **Project Name** | SPECWISE |
| **Category** | AI/ML — Software Engineering Tools |
| **Team** | VetrivelRavichandiran |
| **Repository** | https://github.com/VetrivelRavichandiran/SPECWISE |
| **Tech Stack** | FastAPI, React 18, TypeScript, SQLAlchemy, PyMuPDF, OpenAI API |
| **Development Time** | Completed within hackathon window |

---

## 🎯 Problem Statement

Software projects often begin with vague, informal requirement documents — messages, emails, or informal specs that mix explicit asks, vague wishes, unstated decisions, and occasional contradictions. These gaps don't disappear; they get filled silently, leading to:

- **Unpaid rework** and scope disputes
- **Estimates built on guesses**
- **Misaligned expectations** between clients and developers
- **Risks discovered late** in the development cycle

**SPECWISE solves this** by transforming complex project specifications into structured, evidence-backed engineering intelligence — identifying ambiguities, contradictions, missing requirements, and risks **before implementation begins**.

---

## 💡 Solution

SPECWISE is an intelligent requirement analysis platform that:

1. **Ingests** project documents (PDF, DOCX, TXT, Markdown)
2. **Extracts** structured requirements with categories, priorities, and confidence scores
3. **Detects** ambiguities, contradictions, and missing requirements using AI
4. **Assesses** risks with a structured likelihood × impact matrix
5. **Visualizes** relationships through an interactive evidence graph
6. **Reports** findings in professional PDF format for stakeholder review

---

## ✨ Key Features

### Core Modules
- 📄 **Document Intelligence** — Multi-format upload with automatic text extraction
- 🤖 **AI Requirement Extraction** — Structured extraction with evidence traceability
- ⚠️ **Ambiguity Detection** — Identifies vague/subjective language
- 🔀 **Contradiction Detection** — Finds conflicting requirement pairs
- 🕳️ **Missing Requirement Analysis** — Detects gaps in security, error handling, etc.
- 🛡️ **Risk Intelligence** — Structured risk assessment with interactive matrix
- 🕸️ **Evidence Graph** — Interactive relationship visualization (React Flow)
- 📊 **Intelligence Reports** — Professional PDF export
- 💬 **AI Assistant** — Chat interface for querying project analysis

### Technical Highlights
- **Full-stack application** — Frontend + Backend + Database
- **Production-ready security** — JWT auth, bcrypt, data isolation, input validation
- **Tested** — 32/32 integration tests passing
- **Premium UI/UX** — Dark/light themes, responsive design, smooth animations
- **Graceful degradation** — Works without AI API key using rule-based fallback

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        SPECWISE                                  │
├──────────────────────────────┬──────────────────────────────────┤
│         FRONTEND             │          BACKEND                 │
│   React 18 + TypeScript      │      FastAPI + Python            │
│   Vite + Tailwind CSS        │      SQLAlchemy + SQLite         │
│   React Flow + Framer Motion │      PyMuPDF + python-docx       │
│   TanStack Query             │      OpenAI API (configurable)   │
├──────────────────────────────┴──────────────────────────────────┤
│                    RESTful API (JSON)                            │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Demo

### Live Flow
1. **Register/Login** — Secure JWT-based authentication
2. **Create Project** — Organize requirements by project
3. **Upload Documents** — Drag & drop PDF/DOCX/TXT files
4. **Run Analysis** — AI extracts requirements and detects issues
5. **Review Findings** — Ambiguities, contradictions, missing requirements, risks
6. **Explore Evidence Graph** — Interactive relationship visualization
7. **Generate Report** — Download professional PDF

### Screenshots
*(Add screenshots of your demo here)*

---

## 📊 Impact

### Who Benefits
- **Freelance developers** — Reply to client requests with confidence
- **Small agencies** — Standardize requirement discovery
- **Project managers** — Catch risks before they become problems
- **Students** — Learn to ask the right questions before building

### Value Proposition
- **Reduces rework** by catching ambiguities early
- **Saves time** with automated analysis
- **Improves quality** with structured requirement review
- **Provides evidence** for every finding

---

## 🔮 Future Roadmap

- **Multi-language support** — Analysis for non-English documents
- **Collaboration features** — Team workspaces and shared analysis
- **Integration** — Slack, Jira, GitHub integrations
- **Advanced AI** — Multi-model support, custom prompt templates
- **Version comparison** — Track requirement changes across document revisions
- **Mobile app** — On-the-go requirement review

---

## 🏅 Innovation Highlights

1. **Evidence-first analysis** — Every finding is traceable to its source document
2. **Interactive evidence graph** — Visualize relationships between requirements, findings, and risks
3. **Graceful AI degradation** — Full functionality without API keys using rule-based fallback
4. **Premium enterprise UX** — Professional-grade interface inspired by Linear, Vercel, Stripe
5. **Complete full-stack implementation** — Not a prototype; a working, tested product

---

## 📝 Declaration

This project was developed independently for the CodeAstra 2026 hackathon. All code is original work, with open-source libraries used appropriately and cited.

---

## 📬 Contact

**VetrivelRavichandiran**
- GitHub: https://github.com/VetrivelRavichandiran
- Email: vetrivelrp2005@gmail.com
- Repository: https://github.com/VetrivelRavichandiran/SPECWISE

---

<div align="center">

**Thank you for considering SPECWISE for CodeAstra 2026!** 🚀

⭐ Star the repo if you like the project!

</div>
