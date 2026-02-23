"""
FastAPI application entry point.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.router import api_router
from src.config import get_settings
from src.models import init_db
from src.utils.logging import setup_logging, get_logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    settings = get_settings()
    setup_logging(settings.log_level)
    logger = get_logger(__name__)

    logger.info("hireiq_starting", version="1.0.0")

    # Initialize database tables
    await init_db()
    logger.info("database_initialized")

    yield

    logger.info("hireiq_shutting_down")


app = FastAPI(
    title="HireIQ",
    description="AI-powered candidate screening with 8-dimension scoring, adversarial detection, and RAG Q&A.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API routes
app.include_router(api_router, prefix="/api/v1")


@app.get("/api/v1/health", tags=["System"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "HireIQ",
        "version": "1.0.0",
    }


@app.get("/", tags=["System"])
async def root():
    """Root endpoint with API information."""
    return {
        "service": "HireIQ",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health",
        "endpoints": {
            "upload": "POST /api/v1/upload",
            "screen": "POST /api/v1/screen/{job_id}",
            "status": "GET /api/v1/screen/{job_id}/status",
            "candidates": "GET /api/v1/candidates/{job_id}",
            "candidate_detail": "GET /api/v1/candidate/{candidate_id}",
            "chat": "POST /api/v1/chat",
            "questions": "GET /api/v1/questions/{candidate_id}",
            "bias_report": "GET /api/v1/report/{job_id}/bias",
        },
    }
