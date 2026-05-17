import json
import uuid
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models.application import Application
from models.job import Job
from models.resume import Resume
from models.user import User
from core.database import get_db
from core.security import get_current_user
from agents.graph import apply_graph

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/apply/{job_id}")
async def trigger_apply(
    job_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Reset daily count if new day
    today = datetime.utcnow().date().isoformat()
    if current_user.daily_reset_date != today:
        current_user.daily_apply_count = 0
        current_user.daily_reset_date = today

    if current_user.daily_apply_count >= 50:
        raise HTTPException(status_code=429, detail="Daily limit of 50 applications reached. Resets at midnight UTC.")

    # Duplicate check
    dup = await db.execute(
        select(Application).where(
            Application.user_id == current_user.id,
            Application.job_id == job_id,
        )
    )
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="You have already applied to this job.")

    # Fetch job
    job_res = await db.execute(select(Job).where(Job.id == job_id))
    job = job_res.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Fetch latest resume
    resume_res = await db.execute(
        select(Resume)
        .where(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .limit(1)
    )
    resume = resume_res.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=400, detail="Please upload a resume first.")

    # Create application record
    app_id = str(uuid.uuid4())
    application = Application(
        id=app_id,
        user_id=current_user.id,
        job_id=job_id,
        resume_id=resume.id,
        status="pending",
        match_score=job.match_score,
    )
    db.add(application)
    current_user.daily_apply_count += 1
    await db.flush()

    # Build agent state
    initial_state = {
        "user_id": current_user.id,
        "resume_data": {
            "raw_text": resume.raw_text or "",
            "parsed": json.loads(resume.parsed_json or "{}"),
            "local_path": resume.file_path,
        },
        "user_preferences": {},
        "job_id": job_id,
        "job_data": {
            "best_match": {
                "title": job.title,
                "company": job.company,
                "apply_url": job.apply_url,
                "description": job.description or "",
                "required_skills": json.loads(job.required_skills or "[]"),
            }
        },
        "match_score": job.match_score or 0.0,
        "messages": [],
        "current_step": "init",
        "error": None,
        "retry_count": 0,
        "application_id": app_id,
        "apply_status": "pending",
        "ats_score": None,
        "memory_context": [],
        "applied_jobs_today": current_user.daily_apply_count,
    }

    background_tasks.add_task(_run_graph, initial_state, app_id)

    return {
        "status": "queued",
        "application_id": app_id,
        "message": "Application pipeline started in background.",
    }


async def _run_graph(state: dict, application_id: str):
    try:
        result = await apply_graph.ainvoke(state)
        logger.info(f"Graph completed for {application_id}: {result.get('apply_status')}")
    except Exception as e:
        logger.error(f"Graph failed for {application_id}: {e}")


@router.get("/")
async def list_applications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    skip: int = 0,
    limit: int = 20,
    status: str | None = None,
):
    q = (
        select(Application, Job)
        .join(Job, Application.job_id == Job.id)
        .where(Application.user_id == current_user.id)
        .order_by(Application.created_at.desc())
        .offset(skip).limit(limit)
    )
    if status:
        q = q.where(Application.status == status)
    result = await db.execute(q)
    rows = result.all()
    return [
        {
            "id": app.id,
            "status": app.status,
            "match_score": app.match_score,
            "applied_at": str(app.applied_at) if app.applied_at else None,
            "created_at": str(app.created_at),
            "job": {
                "id": job.id,
                "title": job.title,
                "company": job.company,
                "platform": job.platform,
                "location": job.location,
                "apply_url": job.apply_url,
            },
        }
        for app, job in rows
    ]


@router.get("/{app_id}")
async def get_application(
    app_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Application, Job)
        .join(Job, Application.job_id == Job.id)
        .where(Application.id == app_id, Application.user_id == current_user.id)
    )
    row = result.one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Application not found")
    app, job = row
    return {
        "id": app.id,
        "status": app.status,
        "match_score": app.match_score,
        "cover_letter": app.cover_letter,
        "error_message": app.error_message,
        "applied_at": str(app.applied_at) if app.applied_at else None,
        "created_at": str(app.created_at),
        "job": {
            "id": job.id,
            "title": job.title,
            "company": job.company,
            "platform": job.platform,
            "location": job.location,
            "description": job.description,
            "apply_url": job.apply_url,
        },
    }
