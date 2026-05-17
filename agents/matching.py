import json
import logging
from agents.state import AgentState
from core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

MATCH_PROMPT = """You are a job matching expert. Score compatibility (0-100) between this resume and job.

Resume Skills: {skills}
Experience: {experience} years
Job Titles History: {job_titles}

Job Title: {job_title}
Required Skills: {required_skills}
Job Description (excerpt): {job_description}

Return ONLY raw JSON:
{{"score": <number 0-100>, "missing_skills": [], "reason": ""}}"""


def _keyword_match_score(resume_skills: list, job: dict) -> float:
    """Fast fallback scoring without LLM."""
    required = json.loads(job.get("required_skills") or "[]") if isinstance(job.get("required_skills"), str) else job.get("required_skills", [])
    if not required:
        return 60.0
    resume_lower = {s.lower() for s in resume_skills}
    matched = sum(1 for s in required if s.lower() in resume_lower)
    return round(min(100.0, (matched / len(required)) * 100), 1)


async def matching_node(state: AgentState) -> AgentState:
    try:
        parsed = state["resume_data"].get("parsed", {})
        job_data = state.get("job_data", {})

        # Single job mode (from apply endpoint)
        if "best_match" in job_data:
            job = job_data["best_match"]
            score = await _score_job(parsed, job)
            return {
                **state,
                "match_score": score,
                "job_data": {**job_data, "best_match": {**job, "match_score": score}},
                "current_step": "jobs_matched",
            }

        # Multi-job search mode
        jobs = job_data.get("jobs", [])
        scored = []
        for job in jobs:
            score = await _score_job(parsed, job)
            scored.append({**job, "match_score": score})

        scored.sort(key=lambda j: j["match_score"], reverse=True)
        best = scored[0] if scored else {}

        return {
            **state,
            "job_data": {**job_data, "jobs": scored, "best_match": best},
            "match_score": best.get("match_score", 0.0),
            "current_step": "jobs_matched",
        }

    except Exception as e:
        logger.error(f"matching_node error: {e}")
        return {**state, "error": str(e)}


async def _score_job(parsed: dict, job: dict) -> float:
    if not settings.GROQ_API_KEY:
        return _keyword_match_score(parsed.get("skills", []), job)

    try:
        from langchain_groq import ChatGroq
        from langchain_core.prompts import ChatPromptTemplate

        llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=settings.GROQ_API_KEY, temperature=0)
        prompt = ChatPromptTemplate.from_template(MATCH_PROMPT)
        chain = prompt | llm
        result = await chain.ainvoke({
            "skills": ", ".join(parsed.get("skills", [])),
            "experience": parsed.get("years_experience", 0),
            "job_titles": ", ".join(parsed.get("job_titles", [])),
            "job_title": job.get("title", ""),
            "required_skills": ", ".join(
                json.loads(job["required_skills"]) if isinstance(job.get("required_skills"), str)
                else job.get("required_skills", [])
            ),
            "job_description": (job.get("description") or "")[:1500],
        })
        data = json.loads(result.content.strip())
        return float(data.get("score", 50.0))
    except Exception as e:
        logger.warning(f"LLM scoring failed ({e}), using keyword fallback")
        return _keyword_match_score(parsed.get("skills", []), job)
