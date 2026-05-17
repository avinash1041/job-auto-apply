import json
import uuid
import asyncio
import logging
from fastapi import APIRouter, Depends, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from models.job import Job
from models.user import User
from core.database import get_db
from core.security import get_current_user
from scrapers.naukri import NaukriScraper
from scrapers.indeed import ArbeitnowScraper
from scrapers.remoteok import RemoteOKScraper
from scrapers.remotive import RemotiveScraper

router = APIRouter()
logger = logging.getLogger(__name__)

SCRAPERS = [NaukriScraper, ArbeitnowScraper, RemoteOKScraper, RemotiveScraper]


@router.get("/search")
async def search_jobs(
    role: str = Query(..., description="Job title / role"),
    location: str = Query("remote", description="Location"),
    work_type: str = Query("any", description="remote/hybrid/onsite/any"),
    experience: int = Query(0, description="Years of experience"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    params = {"role": role, "location": location, "work_type": work_type, "experience_years": experience}

    tasks = [
        asyncio.wait_for(Scraper().search(params), timeout=45)
        for Scraper in SCRAPERS
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    all_jobs = []
    for r in results:
        if isinstance(r, list):
            all_jobs.extend(r)

    # Deduplicate
    seen, unique = set(), []
    for job in all_jobs:
        key = (job.get("company", "").lower().strip(), job.get("title", "").lower().strip())
        if key not in seen and key != ("", ""):
            seen.add(key)
            unique.append(job)

    # Persist to DB
    saved = []
    for j in unique:
        job_id = str(uuid.uuid4())
        job = Job(
            id=job_id,
            platform=j.get("platform", "unknown"),
            external_id=j.get("external_id"),
            title=j.get("title", ""),
            company=j.get("company", ""),
            location=j.get("location", ""),
            work_type=j.get("work_type", work_type),
            salary_raw=j.get("salary_raw"),
            description=j.get("description", ""),
            required_skills=json.dumps(j.get("required_skills", [])),
            apply_url=j.get("apply_url", ""),
        )
        db.add(job)
        saved.append({**j, "id": job_id})

    await db.commit()
    return {"total": len(saved), "jobs": saved}


@router.get("/")
async def list_jobs(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    skip: int = 0,
    limit: int = 20,
    platform: str | None = None,
):
    q = select(Job).order_by(Job.posted_at.desc()).offset(skip).limit(limit)
    if platform:
        q = q.where(Job.platform == platform)
    result = await db.execute(q)
    jobs = result.scalars().all()
    return [
        {
            "id": j.id,
            "platform": j.platform,
            "title": j.title,
            "company": j.company,
            "location": j.location,
            "work_type": j.work_type,
            "salary_raw": j.salary_raw,
            "required_skills": json.loads(j.required_skills) if j.required_skills else [],
            "apply_url": j.apply_url,
            "match_score": j.match_score,
            "posted_at": str(j.posted_at),
        }
        for j in jobs
    ]


@router.get("/{job_id}")
async def get_job(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "id": job.id,
        "platform": job.platform,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "work_type": job.work_type,
        "salary_raw": job.salary_raw,
        "description": job.description,
        "required_skills": json.loads(job.required_skills) if job.required_skills else [],
        "apply_url": job.apply_url,
        "match_score": job.match_score,
        "posted_at": str(job.posted_at),
    }
