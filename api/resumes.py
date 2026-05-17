import json
import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models.resume import Resume
from models.user import User
from core.database import get_db
from core.security import get_current_user
from core.config import get_settings
from agents.resume_parser import parse_resume_text

router = APIRouter()
settings = get_settings()
UPLOAD_DIR = Path(settings.UPLOAD_DIR)


def extract_text(path: Path, suffix: str) -> str:
    try:
        if suffix.lower() == ".pdf":
            import pdfplumber
            with pdfplumber.open(str(path)) as pdf:
                return "\n".join(p.extract_text() or "" for p in pdf.pages)
        elif suffix.lower() == ".docx":
            import docx
            doc = docx.Document(str(path))
            return "\n".join(p.text for p in doc.paragraphs)
    except Exception as e:
        return f"[Text extraction failed: {e}]"
    return ""


@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    allowed = {
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }
    suffix = Path(file.filename).suffix.lower()
    if suffix not in (".pdf", ".docx"):
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are allowed")

    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File too large (max {settings.MAX_FILE_SIZE_MB}MB)")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    file_id = str(uuid.uuid4())
    save_path = UPLOAD_DIR / f"{file_id}{suffix}"
    save_path.write_bytes(content)

    raw_text = extract_text(save_path, suffix)
    parsed_data = await parse_resume_text(raw_text)

    resume = Resume(
        id=file_id,
        user_id=current_user.id,
        file_name=file.filename,
        file_path=str(save_path),
        raw_text=raw_text,
        parsed_json=json.dumps(parsed_data),
    )
    db.add(resume)
    await db.flush()

    # Try vector upsert (non-blocking if fails)
    try:
        from rag.vector_store import upsert_resume
        await upsert_resume(current_user.id, parsed_data)
    except Exception:
        pass

    return {"resume_id": file_id, "parsed": parsed_data, "message": "Resume uploaded and parsed successfully"}


@router.get("/")
async def list_resumes(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Resume)
        .where(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
    )
    resumes = result.scalars().all()
    return [
        {
            "id": r.id,
            "file_name": r.file_name,
            "ats_score": r.ats_score,
            "created_at": str(r.created_at),
            "parsed": json.loads(r.parsed_json) if r.parsed_json else {},
        }
        for r in resumes
    ]


@router.get("/{resume_id}")
async def get_resume(
    resume_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id)
    )
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return {
        "id": resume.id,
        "file_name": resume.file_name,
        "parsed": json.loads(resume.parsed_json) if resume.parsed_json else {},
        "raw_text": resume.raw_text,
        "created_at": str(resume.created_at),
    }
