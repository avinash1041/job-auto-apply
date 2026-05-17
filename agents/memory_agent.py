import logging
from datetime import datetime
from agents.state import AgentState
from core.database import AsyncSessionLocal
from models.application import Application

logger = logging.getLogger(__name__)


async def memory_node(state: AgentState) -> AgentState:
    """Persist application result back to the database."""
    app_id = state.get("application_id")
    if not app_id:
        return {**state, "current_step": "memory_stored"}

    try:
        from sqlalchemy import select
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(Application).where(Application.id == app_id)
            )
            app = result.scalar_one_or_none()
            if app:
                app.status = state.get("apply_status", "pending")
                app.error_message = state.get("error")
                app.match_score = state.get("match_score")
                if state.get("apply_status") == "applied":
                    app.applied_at = datetime.utcnow()
                await session.commit()
                logger.info(f"Updated application {app_id} → {app.status}")

        # Optionally store in ChromaDB memory
        try:
            from rag.vector_store import upsert_job
            job = state.get("job_data", {}).get("best_match", {})
            job_id = state.get("job_id", app_id)
            if job:
                await upsert_job(job_id, job)
        except Exception:
            pass

    except Exception as e:
        logger.error(f"memory_node error: {e}")

    return {**state, "current_step": "memory_stored"}
