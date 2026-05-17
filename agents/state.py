from typing import TypedDict, Annotated, Sequence
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    user_id: str
    resume_data: dict
    user_preferences: dict
    job_id: str
    job_data: dict
    match_score: float
    messages: Annotated[Sequence[BaseMessage], add_messages]
    current_step: str
    error: str | None
    retry_count: int
    application_id: str | None
    apply_status: str
    ats_score: float | None
    memory_context: list[dict]
    applied_jobs_today: int
