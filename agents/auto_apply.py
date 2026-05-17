import asyncio
import logging
import sys
from core.config import get_settings
from agents.state import AgentState

logger = logging.getLogger(__name__)


async def auto_apply_node(state: AgentState) -> AgentState:
    job = state["job_data"].get("best_match", {})
    apply_url = job.get("apply_url", "")

    if not apply_url:
        return {**state, "apply_status": "failed", "error": "No apply URL"}

    logger.info(f"Applying to: {job.get('title')} at {job.get('company')}")

    result = await _naukri_apply(apply_url)
    return {
        **state,
        "apply_status": "applied" if result["success"] else "failed",
        "error": result.get("error"),
        "current_step": "applied",
    }


async def _naukri_apply(job_url: str) -> dict:
    settings = get_settings()
    email = settings.NAUKRI_EMAIL
    password = settings.NAUKRI_PASSWORD

    if not email or not password:
        logger.error("NAUKRI_EMAIL or NAUKRI_PASSWORD not set in .env")
        return {"success": False, "error": "Naukri credentials not set"}

    script = f"""
import asyncio
import json

async def run():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
            viewport={{"width": 1366, "height": 768}},
        )
        page = await context.new_page()

        try:
            # Step 1 — Login
            await page.goto("https://www.naukri.com/nlogin/login", wait_until="networkidle", timeout=30000)
            await asyncio.sleep(2)

            await page.fill('input[placeholder="Enter your active Email ID / Username"]', "{email}")
            await asyncio.sleep(0.5)
            await page.fill('input[placeholder="Enter your password"]', "{password}")
            await asyncio.sleep(0.5)
            await page.click('button[type="submit"]')
            await asyncio.sleep(4)

            # Step 2 — Go to job page
            await page.goto("{job_url}", wait_until="networkidle", timeout=30000)
            await asyncio.sleep(3)

            # Step 3 — Click Apply
            applied = False
            for sel in [
                'button:has-text("Apply")',
                'a:has-text("Apply")',
                'button:has-text("Easy Apply")',
                '[class*="apply-button"]',
                '[id*="apply-button"]',
            ]:
                try:
                    btn = await page.query_selector(sel)
                    if btn:
                        await btn.click()
                        await asyncio.sleep(3)
                        applied = True
                        break
                except:
                    pass

            if applied:
                print(json.dumps({{"success": True}}))
            else:
                print(json.dumps({{"success": False, "error": "Apply button not found"}}))

        except Exception as e:
            print(json.dumps({{"success": False, "error": str(e)}}))
        finally:
            await asyncio.sleep(2)
            await browser.close()

asyncio.run(run())
"""

    try:
        proc = await asyncio.create_subprocess_exec(
            sys.executable, "-c", script,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=90)
        output = stdout.decode().strip()
        if output:
            import json
            return json.loads(output)
        err = stderr.decode().strip()
        logger.error(f"Browser error: {err[:300]}")
        return {"success": False, "error": err[:200]}
    except asyncio.TimeoutError:
        return {"success": False, "error": "Browser timeout"}
    except Exception as e:
        return {"success": False, "error": str(e)}