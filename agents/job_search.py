import asyncio
import logging
from agents.state import AgentState
from scrapers.naukri import NaukriScraper
from scrapers.indeed import ArbeitnowScraper
from scrapers.remoteok import RemoteOKScraper
from scrapers.remotive import RemotiveScraper

logger = logging.getLogger(__name__)
SCRAPERS = [NaukriScraper, ArbeitnowScraper, RemoteOKScraper, RemotiveScraper]


async def search_jobs_node(state: AgentState) -> AgentState:
    try:
        parsed = state["resume_data"].get("parsed", {})
        prefs = state.get("user_preferences", {})

        roles = prefs.get("preferred_roles") or parsed.get("job_titles", ["Software Engineer"])
        locations = prefs.get("preferred_locations") or parsed.get("preferred_locations", ["Remote"])

        params = {
            "role": roles[0] if roles else "Software Engineer",
            "location": locations[0] if locations else "Remote",
            "work_type": prefs.get("work_type", "any"),
            "experience_years": parsed.get("years_experience", 0),
            "skills": parsed.get("skills", []),
        }

        tasks = [
            asyncio.wait_for(Scraper().search(params), timeout=45)
            for Scraper in SCRAPERS
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_jobs = []
        for r in results:
            if isinstance(r, list):
                all_jobs.extend(r)

        seen, unique = set(), []
        for job in all_jobs:
            key = (job.get("company", "").lower(), job.get("title", "").lower())
            if key not in seen:
                seen.add(key)
                unique.append(job)

        logger.info(f"Job search found {len(unique)} unique jobs")
        return {**state, "job_data": {**state.get("job_data", {}), "jobs": unique}, "current_step": "jobs_fetched"}

    except Exception as e:
        logger.error(f"search_jobs_node error: {e}")
        return {**state, "error": str(e), "apply_status": "failed"}
