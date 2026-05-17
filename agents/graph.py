import logging
from langgraph.graph import StateGraph, END
from agents.state import AgentState
from agents.job_search import search_jobs_node
from agents.matching import matching_node
from agents.auto_apply import auto_apply_node
from agents.memory_agent import memory_node
from agents.notification import notification_node

logger = logging.getLogger(__name__)


def route_after_matching(state: AgentState) -> str:
    if state.get("error"):
        return "store_memory"
    if state.get("applied_jobs_today", 0) >= 50:
        logger.info("Daily limit reached — skipping apply")
        return "store_memory"
    if state.get("match_score", 0) < 60.0:
        logger.info(f"Match score {state.get('match_score')} below threshold — skipping")
        return "store_memory"
    return "auto_apply"


def build_graph():
    wf = StateGraph(AgentState)
    wf.add_node("search_jobs",  search_jobs_node)
    wf.add_node("match_jobs",   matching_node)
    wf.add_node("auto_apply",   auto_apply_node)
    wf.add_node("store_memory", memory_node)
    wf.add_node("notify",       notification_node)

    wf.set_entry_point("search_jobs")
    wf.add_edge("search_jobs", "match_jobs")
    wf.add_conditional_edges(
        "match_jobs",
        route_after_matching,
        {"auto_apply": "auto_apply", "store_memory": "store_memory"},
    )
    wf.add_edge("auto_apply",   "store_memory")
    wf.add_edge("store_memory", "notify")
    wf.add_edge("notify",       END)
    return wf.compile()


apply_graph = build_graph()
