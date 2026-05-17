from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case
from models.application import Application
from models.job import Job
from models.resume import Resume
from core.database import get_db
from core.security import get_current_user
from models.user import User

router = APIRouter()


@router.get("/stats")
async def get_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stats = await db.execute(
        select(
            func.count(Application.id).label("total"),
            func.sum(case((Application.status == "applied", 1), else_=0)).label("applied"),
            func.sum(case((Application.status == "failed", 1), else_=0)).label("failed"),
            func.sum(case((Application.status == "pending", 1), else_=0)).label("pending"),
            func.sum(case((Application.status == "skipped", 1), else_=0)).label("skipped"),
            func.avg(Application.match_score).label("avg_match_score"),
        ).where(Application.user_id == current_user.id)
    )
    row = stats.one()

    platform_stats = await db.execute(
        select(Job.platform, func.count(Application.id).label("count"))
        .join(Application, Application.job_id == Job.id)
        .where(Application.user_id == current_user.id)
        .group_by(Job.platform)
    )

    resume_count = await db.execute(
        select(func.count(Resume.id)).where(Resume.user_id == current_user.id)
    )

    return {
        "total_applications": row.total or 0,
        "applied": row.applied or 0,
        "failed": row.failed or 0,
        "pending": row.pending or 0,
        "skipped": row.skipped or 0,
        "avg_match_score": round(float(row.avg_match_score or 0), 1),
        "daily_limit_used": current_user.daily_apply_count,
        "daily_limit_total": 50,
        "resume_count": resume_count.scalar() or 0,
        "platform_breakdown": [
            {"platform": r.platform, "count": r.count}
            for r in platform_stats.all()
        ],
    }


@router.get("/recent-applications")
async def recent_applications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Application, Job)
        .join(Job, Application.job_id == Job.id)
        .where(Application.user_id == current_user.id)
        .order_by(Application.created_at.desc())
        .limit(5)
    )
    rows = result.all()
    return [
        {
            "id": app.id,
            "status": app.status,
            "match_score": app.match_score,
            "created_at": str(app.created_at),
            "job_title": job.title,
            "company": job.company,
            "platform": job.platform,
        }
        for app, job in rows
    ]
