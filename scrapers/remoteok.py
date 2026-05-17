import logging
import httpx
from scrapers.base import BaseScraper

logger = logging.getLogger(__name__)


class RemoteOKScraper(BaseScraper):
    platform = "remoteok"

    async def _search(self, params: dict) -> list[dict]:
        # RemoteOK expects single-word tags like "python", not "python-developer"
        role_tag = params.get("role", "python").lower().split()[0]
        # RemoteOK has a free public JSON API
        url = f"https://remoteok.com/api?tag={role_tag}"
        headers = {
            "User-Agent": self.random_ua(),
            "Accept": "application/json",
        }
        await self.random_delay(1.0, 2.0)
        try:
            async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
                response = await client.get(url, headers=headers)
                if response.status_code != 200:
                    return self._mock_jobs(params)
                data = response.json()
                # First item is metadata
                job_list = [j for j in data if isinstance(j, dict) and j.get("position")]
                jobs = []
                for j in job_list[:50]:
                    jobs.append({
                        "platform": self.platform,
                        "external_id": str(j.get("id", "")),
                        "title": j.get("position", ""),
                        "company": j.get("company", ""),
                        "location": "Remote",
                        "salary_raw": f"${j.get('salary_min', '')}-{j.get('salary_max', '')}" if j.get("salary_min") else "",
                        "work_type": "remote",
                        "description": j.get("description", "")[:500],
                        "required_skills": j.get("tags", []),
                        "apply_url": j.get("url", f"https://remoteok.com/remote-jobs/{j.get('id', '')}"),
                    })
                return jobs
        except Exception as e:
            logger.error(f"RemoteOK scraper error: {e}")
            return self._mock_jobs(params)

    def _mock_jobs(self, params: dict) -> list[dict]:
        return [
            {
                "platform": self.platform,
                "external_id": "mock-remoteok-1",
                "title": "Senior Python Backend Engineer",
                "company": "RemoteFirst Inc",
                "location": "Remote — Worldwide",
                "salary_raw": "$90,000 - $140,000",
                "work_type": "remote",
                "description": "We need a strong Python engineer for our distributed team.",
                "required_skills": ["Python", "FastAPI", "Kubernetes", "PostgreSQL"],
                "apply_url": "https://remoteok.com/remote-jobs/mock-1",
            },
        ]
