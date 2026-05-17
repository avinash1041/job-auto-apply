import logging
from agents.state import AgentState

logger = logging.getLogger(__name__)


async def notification_node(state: AgentState) -> AgentState:
    """Send notifications — currently logs only; extend with email/Slack/Telegram."""
    status = state.get("apply_status", "unknown")
    job = state.get("job_data", {}).get("best_match", {})
    title = job.get("title", "Unknown Role")
    company = job.get("company", "Unknown Company")

    emoji = {"applied": "✅", "failed": "❌", "skipped": "⏭️", "pending": "⏳"}.get(status, "ℹ️")
    logger.info(f"{emoji} Application {status.upper()} — {title} at {company}")

    # TODO: plug in email / Slack / Telegram here
    # Example:
    # if settings.SLACK_WEBHOOK_URL:
    #     await send_slack(f"{emoji} {status}: {title} at {company}")

    return {**state, "current_step": "done"}
