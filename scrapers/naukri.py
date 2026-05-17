import logging
from core.config import get_settings
import httpx
from scrapers.base import BaseScraper

logger = logging.getLogger(__name__)


class NaukriScraper(BaseScraper):
    platform = "naukri"

    async def _search(self, params: dict) -> list[dict]:
        cookie = get_settings().NAUKRI_COOKIE.strip()
        role = params.get("role", "Python Developer")
        location = params.get("location", "")
        exp = params.get("experience_years", 0)

        if not cookie:
            logger.warning("NAUKRI_COOKIE not set — skipping Naukri")
            return []

        # Use Naukri's internal JSON search API with cookie auth (fast, no Playwright needed)
        loc = location if location.lower() not in ("remote", "any", "") else ""
        url = "https://www.naukri.com/jobapi/v3/search"
        query_params = {
            "noOfResults": 50,
            "urlType": "search_by_key_loc",
            "searchType": "adv",
            "keyword": role,
            "location": loc,
            "experience": exp,
            "k": role,
            "src": "jobsearchDeskGNB",
        }
        # Extract nauk_at JWT from cookie string for the Authorization header
        nauk_at = ""
        for part in cookie.split(";"):
            part = part.strip()
            if part.startswith("nauk_at="):
                nauk_at = part[len("nauk_at="):].strip()
                break

        headers = {
            "Cookie": cookie,
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Accept-Language": "en-US,en;q=0.9",
            "X-Requested-With": "XMLHttpRequest",
            "appid": "109",
            "clientid": "d3skt0p",
            "systemid": "Naukri",
            "Referer": "https://www.naukri.com/",
            "Origin": "https://www.naukri.com",
        }
        if nauk_at:
            headers["Authorization"] = f"Bearer {nauk_at}"

        try:
            async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
                response = await client.get(url, params=query_params, headers=headers)
                if response.status_code != 200:
                    logger.warning(f"Naukri API returned HTTP {response.status_code}")
                    return []

                data = response.json()
                job_details = data.get("jobDetails", [])
                jobs = []
                for j in job_details:
                    placeholders = j.get("placeholders", [])
                    loc_str = ", ".join(
                        p.get("label", "") for p in placeholders if p.get("type") == "location"
                    )
                    salary = ", ".join(
                        p.get("label", "") for p in placeholders if p.get("type") == "salary"
                    )
                    tags = [t.get("label", "") for t in j.get("tagsAndSkills", [])]
                    link = j.get("jdURL", "")
                    jobs.append({
                        "platform": "naukri",
                        "external_id": str(j.get("jobId", link)),
                        "title": j.get("title", "").strip(),
                        "company": j.get("companyName", "").strip(),
                        "location": loc_str or location,
                        "salary_raw": salary,
                        "work_type": "onsite",
                        "description": j.get("jobDescription", "")[:500],
                        "required_skills": tags,
                        "apply_url": link,
                    })

                logger.info(f"Naukri API returned {len(jobs)} jobs")
                return jobs
        except Exception as e:
            logger.error(f"Naukri scraper error: {e}")
            return []