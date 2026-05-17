import json
import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from models.user_preference import UserPreference
from models.user import User
from core.database import get_db
from core.security import get_current_user

router = APIRouter()


class PreferenceUpdate(BaseModel):
    preferred_roles: list[str] = []
    preferred_locations: list[str] = []
    work_type: str = "any"
    salary_min: float | None = None
    salary_max: float | None = None
    daily_limit: int = 50
    naukri_email: str | None = None
    naukri_password: str | None = None
    linkedin_email: str | None = None
    linkedin_password: str | None = None


@router.get("/")
async def get_preferences(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(UserPreference).where(UserPreference.user_id == current_user.id)
    )
    pref = result.scalar_one_or_none()
    if not pref:
        return {}
    return {
        "preferred_roles": json.loads(pref.preferred_roles or "[]"),
        "preferred_locations": json.loads(pref.preferred_locations or "[]"),
        "work_type": pref.work_type,
        "salary_min": pref.salary_min,
        "salary_max": pref.salary_max,
        "daily_limit": pref.daily_limit,
        "naukri_email": pref.naukri_email,
        "linkedin_email": pref.linkedin_email,
    }


@router.post("/")
async def save_preferences(
    payload: PreferenceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(UserPreference).where(UserPreference.user_id == current_user.id)
    )
    pref = result.scalar_one_or_none()
    if not pref:
        pref = UserPreference(id=str(uuid.uuid4()), user_id=current_user.id)
        db.add(pref)

    pref.preferred_roles = json.dumps(payload.preferred_roles)
    pref.preferred_locations = json.dumps(payload.preferred_locations)
    pref.work_type = payload.work_type
    pref.salary_min = payload.salary_min
    pref.salary_max = payload.salary_max
    pref.daily_limit = payload.daily_limit
    if payload.naukri_email:
        pref.naukri_email = payload.naukri_email
    if payload.naukri_password:
        pref.naukri_password = payload.naukri_password
    if payload.linkedin_email:
        pref.linkedin_email = payload.linkedin_email
    if payload.linkedin_password:
        pref.linkedin_password = payload.linkedin_password

    await db.flush()
    return {"message": "Preferences saved successfully"}
