# ⚡ JobPilot — AI-Powered Multi-Agent Job Auto Apply Platform

> Automatically search, match, and apply to jobs on **Naukri** and other platforms using LangGraph AI agents, Playwright browser automation, and a clean dark dashboard UI.

[![Python](https://img.shields.io/badge/Python-3.11+-blue?style=flat-square&logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-1.0-orange?style=flat-square)](https://langchain-ai.github.io/langgraph/)
[![Playwright](https://img.shields.io/badge/Playwright-1.49-purple?style=flat-square)](https://playwright.dev/python/)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)
[![GitHub](https://img.shields.io/badge/GitHub-avinash1041-black?style=flat-square&logo=github)](https://github.com/avinash1041/job-auto-apply)

---

## 📸 Screenshots

### Dashboard
![Dashboard](frontend/static/media/dashboard.png)

### Job Feed
![Job Feed](frontend/static/media/jobs feed.png)

### Applications Tracker
![Applications](frontend/static/media/applications.png)

### Resume Parser
![Resume](frontend/static/media/settings.png)

---

## 🎯 What It Does

| Feature | Status |
|---|---|
| Upload Resume PDF/DOCX + AI parse with Groq LLM | ✅ Working |
| Search jobs — Naukri via Playwright login, RemoteOK API | ✅ Working |
| AI job-resume matching score 0–100% | ✅ Working |
| One-click Auto Apply via Playwright browser automation | ✅ Working |
| 50 applications/day limit with duplicate prevention | ✅ Working |
| Dashboard with stats, donut chart, platform breakdown | ✅ Working |
| Applications history with filters | ✅ Working |
| ChromaDB vector store for semantic search | ✅ Working |
| LangGraph multi-agent orchestration | ✅ Working |

---

## 🏗️ Architecture

```
User → FastAPI + Starlette → LangGraph Multi-Agent Pipeline
                                  ├── Resume Parser Agent  (Groq llama-3.3-70b-versatile)
                                  ├── Job Search Agent     (Naukri + RemoteOK + JSearch)
                                  ├── Matching Agent       (LLM scoring + keyword fallback)
                                  ├── Auto Apply Agent     (Playwright browser automation)
                                  ├── Memory Agent         (SQLite + ChromaDB)
                                  └── Notification Agent   (logs extendable to email/Slack)
```

---

## 🚀 Quick Start

```bash
# 1. Clone
git clone https://github.com/avinash1041/job-auto-apply.git
cd job-auto-apply

# 2. Virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt
pip install itsdangerous email-validator bcrypt==4.0.1
playwright install chromium

# 4. Configure
copy .env.example .env         # Windows
cp .env.example .env           # macOS/Linux
# Edit .env and fill your keys

# 5. Run
uvicorn main:app --port 8000
```

Open → **http://localhost:8000**

---

## 🔑 Environment Variables

```env
SECRET_KEY=your-random-256bit-secret
GROQ_API_KEY=gsk_...                    # Free at console.groq.com
GROQ_MODEL=llama-3.3-70b-versatile

NAUKRI_EMAIL=your@email.com             # Naukri login for scraping + applying
NAUKRI_PASSWORD=yourpassword

JSEARCH_API_KEY=your_rapidapi_key       # Optional — free at rapidapi.com/jsearch

DATABASE_URL=sqlite+aiosqlite:///./job_apply.db
CHROMA_PERSIST_DIR=./chroma_db
UPLOAD_DIR=./uploads
DAILY_APPLY_LIMIT=50
```

---

## 📂 Project Structure

```
job-auto-apply/
├── main.py                    # FastAPI + Starlette entrypoint
├── core/                      # Config, DB, security
├── api/                       # Route handlers
├── agents/                    # LangGraph AI agents
├── scrapers/                  # Naukri, RemoteOK, JSearch, Indeed
├── rag/                       # ChromaDB + embeddings
├── models/                    # SQLAlchemy ORM
├── workers/                   # Celery tasks (optional)
├── frontend/                  # HTML/CSS/JS dashboard
│   └── static/img/            # Screenshots
├── .env.example
├── requirements.txt
├── GUIDE.txt
└── README.md
```

---

## 🤖 AI Agent Pipeline

```
User clicks Apply
      │
      ▼
search_jobs_node ── Naukri (Playwright) + RemoteOK + JSearch
      │
      ▼
matching_node ───── Groq LLM scores resume vs job (0–100%)
      │
      ▼
score >= 60% AND daily < 50?
      │ YES                    │ NO
      ▼                        ▼
auto_apply_node          store_memory (skipped)
(Playwright)
      │
      ▼
memory_node ──────── update SQLite + ChromaDB
      │
      ▼
notification_node ── log result
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI 0.115, Starlette, Python 3.13 |
| AI Agents | LangGraph 1.0, LangChain, Groq llama-3.3-70b-versatile |
| Browser | Playwright 1.49 Chromium headless |
| Database | SQLite dev, PostgreSQL prod |
| Vector DB | ChromaDB local, Pinecone prod |
| Embeddings | Sentence Transformers all-MiniLM-L6-v2 |
| Frontend | HTML5, CSS3, Vanilla JS served by Starlette |

---

## 📊 Job Sources

| Platform | Method | Status |
|---|---|---|
| Naukri | Playwright browser login + scrape | ✅ Working |
| RemoteOK | Free public JSON API | ✅ Working |
| JSearch | RapidAPI aggregator | ✅ Working |
| Indeed | RSS feed | ⚠️ Blocked |

---

## ⚠️ Known Issues and Fixes

| Issue | Fix |
|---|---|
| ModuleNotFoundError itsdangerous | pip install itsdangerous |
| ImportError email-validator | pip install email-validator |
| bcrypt password error | pip install bcrypt==4.0.1 |
| Playwright NotImplementedError Windows | Run without --reload flag |
| Only 1-3 jobs showing | Add NAUKRI_EMAIL + NAUKRI_PASSWORD in .env |
| Groq model decommissioned | Use GROQ_MODEL=llama-3.3-70b-versatile |

---

## 📄 Pages

| Page | URL |
|---|---|
| Dashboard | / |
| Job Feed | /jobs.html |
| Applications | /applications.html |
| Resume | /resume.html |
| Settings | /settings.html |
| API Docs | /api/docs |

---

## 👤 Author

**Avinash Jadhav**
- GitHub: [@avinash1041](https://github.com/avinash1041)
- Email: jadhavavinash1041@gmail.com
- Location: Pune, India

