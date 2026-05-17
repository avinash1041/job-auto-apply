import logging
from core.config import get_settings
from rag.embeddings import embed_text

logger = logging.getLogger(__name__)
settings = get_settings()

_client = None
_resume_col = None
_job_col = None


def _get_collections():
    global _client, _resume_col, _job_col
    if _client is None:
        try:
            import chromadb
            from chromadb.config import Settings as CS
            _client = chromadb.PersistentClient(
                path=settings.CHROMA_PERSIST_DIR,
                settings=CS(anonymized_telemetry=False),
            )
            _resume_col = _client.get_or_create_collection("resumes")
            _job_col    = _client.get_or_create_collection("jobs")
        except Exception as e:
            logger.warning(f"ChromaDB not available: {e}")
    return _resume_col, _job_col


async def upsert_resume(user_id: str, parsed: dict):
    resume_col, _ = _get_collections()
    if resume_col is None:
        return
    text = " ".join(parsed.get("skills", [])) + " " + parsed.get("summary", "")
    embedding = await embed_text(text)
    try:
        resume_col.upsert(
            ids=[f"resume-{user_id}"],
            embeddings=[embedding],
            metadatas=[{"user_id": user_id, "skills": str(parsed.get("skills", []))}],
        )
    except Exception as e:
        logger.warning(f"ChromaDB upsert_resume failed: {e}")


async def upsert_job(job_id: str, job: dict):
    _, job_col = _get_collections()
    if job_col is None:
        return
    skills = job.get("required_skills", [])
    if isinstance(skills, str):
        import json
        try:
            skills = json.loads(skills)
        except Exception:
            skills = []
    text = job.get("title", "") + " " + " ".join(skills) + " " + (job.get("description") or "")[:300]
    embedding = await embed_text(text)
    try:
        job_col.upsert(
            ids=[job_id],
            embeddings=[embedding],
            metadatas=[{"title": job.get("title", ""), "company": job.get("company", "")}],
        )
    except Exception as e:
        logger.warning(f"ChromaDB upsert_job failed: {e}")


async def find_matching_jobs(user_id: str, top_k: int = 20) -> list[str]:
    resume_col, job_col = _get_collections()
    if resume_col is None or job_col is None:
        return []
    try:
        res = resume_col.get(ids=[f"resume-{user_id}"], include=["embeddings"])
        if not res or not res.get("embeddings"):
            return []
        embedding = res["embeddings"][0]
        results = job_col.query(query_embeddings=[embedding], n_results=top_k)
        return results["ids"][0] if results.get("ids") else []
    except Exception as e:
        logger.warning(f"ChromaDB find_matching_jobs failed: {e}")
        return []
