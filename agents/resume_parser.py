import json
import logging
import re
from agents.state import AgentState
from core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def _get_llm():
    if not settings.GROQ_API_KEY:
        return None
    from langchain_groq import ChatGroq
    return ChatGroq(model="llama-3.3-70b-versatile", api_key=settings.GROQ_API_KEY, temperature=0, max_tokens=2048)


PARSE_PROMPT = """You are an expert resume parser. Extract structured data from the resume below.
Return ONLY raw JSON — no markdown, no backticks, no explanation.

Resume:
{text}

Return this exact JSON structure:
{{
  "full_name": "",
  "email": "",
  "phone": "",
  "skills": [],
  "years_experience": 0,
  "job_titles": [],
  "education": [],
  "projects": [],
  "preferred_locations": [],
  "expected_salary_usd": null,
  "keywords": [],
  "summary": ""
}}"""


async def parse_resume_text(raw_text: str) -> dict:
    llm = _get_llm()
    if not llm:
        logger.warning("GROQ_API_KEY not set — using mock parser")
        return _mock_parse(raw_text)
    try:
        from langchain_core.prompts import ChatPromptTemplate
        prompt = ChatPromptTemplate.from_template(PARSE_PROMPT)
        chain = prompt | llm
        result = await chain.ainvoke({"text": raw_text[:6000]})
        text = result.content.strip()
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:].strip()
        return json.loads(text)
    except Exception as e:
        logger.error(f"LLM parse failed: {e}, falling back to mock")
        return _mock_parse(raw_text)


def _mock_parse(text: str) -> dict:
    emails = re.findall(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", text, re.I)
    phones = re.findall(r"[\+]?[\d\s\-\(\)]{10,15}", text)
    skill_keywords = [
        "Python", "FastAPI", "Django", "Flask", "JavaScript", "TypeScript",
        "React", "Node.js", "PostgreSQL", "MySQL", "Redis", "Docker",
        "Kubernetes", "AWS", "Azure", "GCP", "Git", "REST", "GraphQL",
        "Machine Learning", "LangChain", "LangGraph", "SQL", "MongoDB",
        "Celery", "RabbitMQ", "Microservices", "CI/CD",
    ]
    found_skills = [s for s in skill_keywords if s.lower() in text.lower()]
    return {
        "full_name": "Resume Owner",
        "email": emails[0] if emails else "",
        "phone": phones[0].strip() if phones else "",
        "skills": found_skills or ["Python", "FastAPI"],
        "years_experience": 3,
        "job_titles": ["Backend Developer", "Software Engineer"],
        "education": [],
        "projects": [],
        "preferred_locations": ["Remote", "Bangalore", "Mumbai"],
        "expected_salary_usd": None,
        "keywords": found_skills[:10],
        "summary": text[:300].replace("\n", " "),
    }


async def resume_parser_node(state: AgentState) -> AgentState:
    try:
        raw_text = state["resume_data"].get("raw_text", "")
        parsed = await parse_resume_text(raw_text)
        return {
            **state,
            "resume_data": {**state["resume_data"], "parsed": parsed},
            "current_step": "resume_parsed",
        }
    except Exception as e:
        logger.error(f"resume_parser_node error: {e}")
        return {**state, "error": str(e), "apply_status": "failed"}
