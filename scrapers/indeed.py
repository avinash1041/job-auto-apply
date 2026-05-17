import logging
import httpx
from scrapers.base import BaseScraper

logger = logging.getLogger(__name__)


class ArbeitnowScraper(BaseScraper):
    """Replaces Indeed — Arbeitnow has a free public JSON API, no auth needed."""
    platform = "arbeitnow"

    async def _search(self, params: dict) -> list[dict]:
        role = params.get("role", "software engineer")
        location = params.get("location", "remote")

        url = "https://www.arbeitnow.com/api/job-board-api"
        query_params = {"search": role, "page": 1}
        headers = {
            "User-Agent": self.random_ua(),
            "Accept": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
                response = await client.get(url, params=query_params, headers=headers)
                if response.status_code != 200:
                    logger.warning(f"Arbeitnow API returned {response.status_code}")
                    return []

                data = response.json()
                jobs_raw = data.get("data", [])[:40]
                jobs = []
                for j in jobs_raw:
                    is_remote = j.get("remote", False)
                    jobs.append({
                        "platform": self.platform,
                        "external_id": j.get("slug", j.get("url", "")),
                        "title": j.get("title", "").strip(),
                        "company": j.get("company_name", "").strip(),
                        "location": j.get("location", "Remote" if is_remote else location),
                        "salary_raw": "",
                        "work_type": "remote" if is_remote else "onsite",
                        "description": j.get("description", "")[:500],
                        "required_skills": j.get("tags", []),
                        "apply_url": j.get("url", ""),
                    })

                logger.info(f"Arbeitnow returned {len(jobs)} jobs")
                return jobs
        except Exception as e:
            logger.error(f"Arbeitnow scraper error: {e}")
            return []
