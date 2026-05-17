import logging
import httpx
from scrapers.base import BaseScraper

logger = logging.getLogger(__name__)

REMOTIVE_CATEGORIES = {
    "python": "software-dev",
    "backend": "software-dev",
    "frontend": "software-dev",
    "fullstack": "software-dev",
    "java": "software-dev",
    "node": "software-dev",
    "react": "software-dev",
    "data": "data",
    "devops": "devops-sysadmin",
    "design": "design",
    "product": "product",
    "marketing": "marketing",
    "sales": "sales",
}


class RemotiveScraper(BaseScraper):
    """Remotive — free public remote jobs API, no auth needed."""
    platform = "remotive"

    async def _search(self, params: dict) -> list[dict]:
        role = params.get("role", "software engineer")
        first_word = role.lower().split()[0]
        category = REMOTIVE_CATEGORIES.get(first_word, "software-dev")

        url = "https://remotive.com/api/remote-jobs"
        query_params = {"category": category, "limit": 50, "search": role}
        headers = {
            "User-Agent": self.random_ua(),
            "Accept": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
                response = await client.get(url, params=query_params, headers=headers)
                if response.status_code != 200:
                    logger.warning(f"Remotive API returned {response.status_code}")
                    return []

                data = response.json()
                jobs_raw = data.get("jobs", [])[:50]
                jobs = []
                for j in jobs_raw:
                    jobs.append({
                        "platform": self.platform,
                        "external_id": str(j.get("id", "")),
                        "title": j.get("title", "").strip(),
                        "company": j.get("company_name", "").strip(),
                        "location": j.get("candidate_required_location", "Remote") or "Remote",
                        "salary_raw": j.get("salary", ""),
                        "work_type": "remote",
                        "description": j.get("description", "")[:500],
                        "required_skills": j.get("tags", []),
                        "apply_url": j.get("url", ""),
                    })

                logger.info(f"Remotive returned {len(jobs)} jobs")
                return jobs
        except Exception as e:
            logger.error(f"Remotive scraper error: {e}")
            return []