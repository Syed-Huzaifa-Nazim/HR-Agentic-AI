# Backend — ClaimVerify AI FastAPI Service

## Purpose
Provides all business APIs, JWT/tenant authorization, PDF/DOCX validation and parsing, deterministic AI agent orchestration, Live Claim Verification Engine, 5-scope token budget gating, and platform admin governance endpoints.

## Folder Structure
- `app/api/routes/` — Thin FastAPI route handlers (`auth`, `companies`, `users`, `jobs`, `candidates`, `resumes`, `interviews`, `portal`, `reports`, `analytics`, `notifications`, `admin`, `health`)
- `app/core/` — Config (`pydantic-settings`), JWT/token security, structured logging, domain errors, rate limiter
- `app/models/` — SQLAlchemy 2.0 ORM models (PostgreSQL + SQLite compatible)
- `app/schemas/` — API DTOs and LLM JSON contracts (`schemas/ai/`)
- `app/services/` — Business logic, storage, token manager, resume parser, report & admin services
- `app/agents/` — Extractor, JD analyzer, planner, context builder, interviewer-evaluator, claim engine, controller, redactor, reporter, and `providers/`
- `app/prompts/` — Versioned prompt templates (`*.v1.txt`)
- `app/database/` — Session management, SQL migrations (`001`–`005`), RLS checks, seed SQL
- `tests/` — `unit/`, `security/`, `ai_eval/`, `integration/`

## Technologies
Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2, PyJWT, httpx, slowapi, pdfplumber, pypdf, python-docx, tiktoken, pytest, ruff.

## Installation
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## How to Run
```powershell
.\.venv\Scripts\uvicorn.exe main:app --host 0.0.0.0 --port 8000 --reload
```
Run tests:
```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
```

## Environment Variables
See `.env.example` for all required variables (`DATABASE_URL`, `SUPABASE_*`, `AI_PROVIDER_CHAIN_*`, `AI_FAKE_PROVIDER`, `ALLOWED_ORIGINS`, budgets).

## Dependencies
Listed in `requirements.txt`. Note: `pdfplumber` and `pypdf` are used instead of AGPL-licensed PDF libraries.

## Development Guidelines
- Keep AI calls outside open DB transactions.
- Every tenant repository query must scope by `company_id`.
- Adding a new AI provider: implement `AIProvider` in `app/agents/providers/` and register it in `router.py`.

## Troubleshooting
- **`LOCAL_DEV_AUTH=true` in production:** deliberately blocked by `Settings` validator.
- **SQLite vs PostgreSQL:** SQLite is supported for local dev/tests; apply `app/database/migrations/001`–`005` on Supabase PostgreSQL for production.
