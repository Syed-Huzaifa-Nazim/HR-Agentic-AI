# System Architecture

## Overview
- **Frontend (`frontend/`)**: React 18 + Vite + TypeScript SPA hosted on Vercel. Talks to Supabase Auth for sign-in/refresh and to FastAPI over REST/JSON. Never queries business tables directly and never holds AI keys or Supabase service-role keys.
- **Backend (`backend/`)**: FastAPI + SQLAlchemy 2.0 hosted on Railway. Enforces JWT verification, tenant isolation (`company_id` scoping), deterministic claim rules, rubric scoring, and 5-scope token budget gating.
- **Database & Storage (`Supabase`)**: PostgreSQL + RLS defense in depth + private `resumes` bucket (`{company_id}/{candidate_id}/{resume_uuid}.{ext}`).
- **AI Layer (`app/agents/`)**: Provider-agnostic `AIProvider` interface with fallback chain (`Gemini`, `Groq`, `OpenRouter`, `Anthropic`, `Ollama`, `FakeAIProvider`) and circuit breakers.

## Architectural Decisions (D1–D15)
All 15 architectural decisions from `PROJECT_BLUEPRINT.md` Section 3 are implemented:
- D1–D3: TypeScript + React + Vite + Tailwind CSS + Glassmorphism tokens + Axios + TanStack Query.
- D4–D6: SQLAlchemy 2.0 + Supabase Auth JWT verification + backend tenant scoping + Postgres RLS.
- D7: 256-bit single-use expiring candidate link tokens stored as SHA-256 hashes.
- D8–D10: Merged Interviewer-Evaluator turn call + deterministic Claim Verification Engine & FSM Controller + provider fallback router.
- D11–D15: `pdfplumber`/`pypdf`/`python-docx` (non-AGPL), `slowapi`, numbered `.sql` migrations, 3s polling, deterministic Python scoring.

## Scale-Up Path
1. Railway Hobby ($5/mo) for always-on backend.
2. Supabase Pro ($25/mo) for automated backups and no 7-day pausing.
3. Paid zero-retention LLM tier for real candidate PII.
4. Redis-backed rate limiting and background worker queue.
