"""
Job Auto Apply Platform — Main Entrypoint
Run: uvicorn main:app --reload --host 0.0.0.0 --port 8000
"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from core.config import get_settings
from core.database import init_db
from api import auth, resumes, jobs, applications, dashboard, preferences

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Starting Job Auto Apply Platform...")
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    await init_db()
    logger.info("✅ Database initialised.")
    yield
    logger.info("👋 Shutting down.")


app = FastAPI(
    title="Job Auto Apply Platform",
    description="AI-powered multi-agent job application automation",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SessionMiddleware, secret_key=settings.SECRET_KEY)

# API Routes
app.include_router(auth.router,         prefix="/api/v1/auth",         tags=["Auth"])
app.include_router(resumes.router,      prefix="/api/v1/resumes",      tags=["Resumes"])
app.include_router(jobs.router,         prefix="/api/v1/jobs",         tags=["Jobs"])
app.include_router(applications.router, prefix="/api/v1/applications", tags=["Applications"])
app.include_router(dashboard.router,    prefix="/api/v1/dashboard",    tags=["Dashboard"])
app.include_router(preferences.router,  prefix="/api/v1/preferences",  tags=["Preferences"])


@app.get("/api/health", tags=["Health"])
async def health():
    return {"status": "ok", "version": "1.0.0"}


# Serve static frontend — must be LAST
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
