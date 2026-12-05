# ClaimVerify AI — Evidence-Linked HR Screening SaaS

## Purpose
ClaimVerify AI is an evidence-linked first-round AI screening platform for hiring teams. A recruiter creates a job position, uploads a candidate's PDF or DOCX resume, generates a structured screening plan, and sends a single-use expiring portal link. During the adaptive text interview, every answer updates a **Live Claim Verification Map** (`UNVERIFIED`, `VERIFIED`, `WEAK`, `CONTRADICTION` / *Needs clarification*) backed by verbatim quotes from the candidate's own words.

## Folder Structure
```
.
├── frontend/          # React 18 + Vite + TypeScript + Tailwind CSS Glassmorphism SPA
├── backend/           # FastAPI + SQLAlchemy 2.0 + Deterministic AI Agents + Pytest suite
├── docs/              # Architecture, DB schema, API, AI/Prompt/Token, Deployment, SQA docs
├── PROJECT_BLUEPRINT.md
└── README.md
```

## Technologies
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, TanStack Query, Axios, Recharts, Supabase JS (Auth)
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2, pdfplumber, pypdf, python-docx, slowapi, PyJWT
- **Database & Auth:** Supabase PostgreSQL + RLS + Storage (with SQLite + local dev auth fallback for zero-cost testing)
- **AI Providers:** Provider-agnostic router (`Gemini`, `Groq`, `OpenRouter`, `Anthropic`, `Ollama`, and `FakeAIProvider`)

## Installation
1. **Backend:**
   ```powershell
   python -m venv backend\.venv
   backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   ```
2. **Frontend:**
   ```powershell
   cd frontend
   npm install
   ```

## How to Run
1. Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env`.
2. For local offline demo/SQA mode: set `LOCAL_DEV_AUTH=true`, `AI_FAKE_PROVIDER=true` in `backend/.env`, and `VITE_DEV_AUTH=true` in `frontend/.env`.
3. Start backend:
   ```powershell
   cd backend
   .\.venv\Scripts\uvicorn.exe main:app --reload --port 8000
   ```
4. Start frontend:
   ```powershell
   cd frontend
   npm run dev
   ```

## Environment Variables
See [`backend/.env.example`](backend/.env.example) and [`frontend/.env.example`](frontend/.env.example).

## Dependencies
- Backend: [`backend/requirements.txt`](backend/requirements.txt)
- Frontend: [`frontend/package.json`](frontend/package.json)

## Development Guidelines
- Keep frontend, backend, and docs cleanly separated.
- Deterministic Python code enforces claim statuses, rubric aggregation, budgets, and tenant isolation.
- Never place Supabase service-role keys or AI API keys in `frontend/`.
- Update matching files under `docs/` whenever endpoints, schemas, prompts, or limits change.

## Troubleshooting
- **Windows PowerShell `npm` script policy error:** use `npm.cmd` instead of `npm`.
- **Cold starts on free hosting:** frontend shows "Waking up the server…" and retries `/health`.
- **Full documentation:** see [`docs/README.md`](docs/README.md).
