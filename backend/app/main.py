"""FastAPI application entry point.

Isometric Drawing to MTO Generator — Backend API.
Processes piping isometric drawings using AI vision pipeline
and generates structured Material Take-Off (MTO) reports.
"""

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routes import health_router, mto_router, upload_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown logic."""
    # Startup
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Upload directory: {upload_dir.resolve()}")
    logger.info(f"Mock mode: {settings.use_mock}")
    if settings.use_mock:
        logger.warning(
            "No API key configured — running with mock pipeline. "
            "Set GEMINI_API_KEY in .env for real extraction."
        )
    elif settings.gemini_api_key.strip() and settings.openrouter_api_key.strip():
        logger.info(
            "Both Gemini and OpenRouter keys configured — using Fallback pipeline "
            "(tries Gemini first, falls back to OpenRouter on failure)."
        )
    elif settings.gemini_api_key.strip():
        logger.info("Gemini API key configured — using native Gemini extraction pipeline.")
    else:
        logger.info("OpenRouter API key configured — using OpenRouter extraction pipeline.")

    yield

    # Shutdown
    logger.info("Application shutting down.")


app = FastAPI(
    title="Isometric MTO Generator API",
    description=(
        "AI-powered Material Take-Off (MTO) extraction from piping isometric drawings. "
        "Upload a piping isometric drawing (PNG, JPG, or PDF) and get a structured MTO "
        "with pipe, fittings, flanges, valves, gaskets, and bolt sets."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow Next.js dev server and deployed frontend
cors_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
]
frontend_url = os.getenv("FRONTEND_URL")
if frontend_url:
    cors_origins.append(frontend_url)
    if frontend_url.endswith("/"):
        cors_origins.append(frontend_url.rstrip("/"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(health_router, tags=["Health"])
app.include_router(upload_router, tags=["Upload"])
app.include_router(mto_router, tags=["MTO"])
