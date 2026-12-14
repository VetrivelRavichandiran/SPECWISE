"""SPECWISE Backend - FastAPI Application"""
import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from app.core.config import settings
from app.services.ai_service import ai_service
from app.core.database import init_db, get_db
from app.core.migrations import run_migrations
from app.api import (
    auth, projects, documents, analysis, requirements, findings, risks, reports,
    dashboard, relationships, quality,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("specwise")


def ensure_upload_dirs() -> str:
    """Create the upload folders. Fall back if the configured path is not writable.

    A disk that is not mounted, or mounted at a sub-folder, makes the configured
    path read-only. The app must still start in that case, so try the local
    folder next and use it for the rest of the process.
    """
    fallback = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
    for path in dict.fromkeys([settings.UPLOAD_DIR, fallback]):
        try:
            os.makedirs(os.path.join(path, "reports"), exist_ok=True)
        except OSError as exc:
            logger.warning("Upload folder %s is not usable: %s", path, exc)
            continue
        if path != settings.UPLOAD_DIR:
            logger.warning("Using fallback upload folder %s instead of %s",
                           path, settings.UPLOAD_DIR)
            settings.UPLOAD_DIR = path
        return path
    logger.error("No writable upload folder found; uploads will fail")
    return settings.UPLOAD_DIR


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events for startup and shutdown."""
    # Startup
    init_db()
    run_migrations()
    ensure_upload_dirs()
    logger.info(f"SPECWISE {settings.APP_VERSION} started. AI enabled: {settings.AI_ENABLED}")
    yield
    # Shutdown
    logger.info("SPECWISE shutting down...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Powered Requirement Intelligence Platform",
    lifespan=lifespan
)


# CORS Configuration
def get_cors_origins():
    """Get CORS origins from settings or environment."""
    origins = list(settings.cors_origins_list)

    # In production, also allow the same domain (for static frontend)
    if settings.ENVIRONMENT == "production":
        origins.extend([
            "*",  # Allow all in production if serving frontend same-origin
        ])

    # Remove duplicates while preserving order
    return list(dict.fromkeys(origins))


app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=settings.ENVIRONMENT != "production",
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


# Ensure upload directories exist
ensure_upload_dirs()

# Include routers
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(documents.router)
app.include_router(analysis.router)
app.include_router(requirements.router)
app.include_router(findings.router)
app.include_router(risks.router)
app.include_router(reports.router)
app.include_router(dashboard.router)
app.include_router(relationships.router)
app.include_router(quality.router)


# Serve static frontend files (for single-platform deployment)
STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.exists(STATIC_DIR):
    app.mount("/assets", StaticFiles(directory=os.path.join(STATIC_DIR, "assets")), name="assets")
    app.mount("/public", StaticFiles(directory=os.path.join(STATIC_DIR, "public")), name="public")

    @app.get("/")
    async def serve_root():
        return FileResponse(os.path.join(STATIC_DIR, "index.html"))

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        # Don't interfere with API routes
        if full_path.startswith("api/"):
            return JSONResponse({"detail": "Not found"}, status_code=404)
        file_path = os.path.join(STATIC_DIR, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        # SPA fallback - return index.html for client-side routes
        return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/health")
async def health_check():
    ai_health = await ai_service.health()
    analysis_engine = ai_health.get("provider") if ai_health.get("ok") else "rule-based"
    return {
        "status": "ok",
        "version": settings.APP_VERSION,
        "ai_enabled": settings.AI_ENABLED,
        "analysis_engine": analysis_engine,
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
    }


@app.get("/api")
def api_root():
    return {
        "message": "SPECWISE API",
        "version": settings.APP_VERSION,
        "docs": "/api/docs",
        "health": "/api/health"
    }