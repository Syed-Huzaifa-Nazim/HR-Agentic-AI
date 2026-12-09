# 🧾 ClaimVerify AI — Evidence-Linked HR Screening Platform

A multi-tenant **HR SaaS** that runs the first round of candidate screening with an **adaptive AI interviewer**. ClaimVerify AI reads a candidate's resume, extracts the claims worth checking, plans a tailored interview, and then tracks every claim on a **Live Claim Verification Map**, each status backed by a verbatim quote from the candidate's own answers.

> **Status:** MVP (v1.0.0). Runs fully offline in local dev mode with a fake AI provider, so no paid keys are needed for testing.
>
> 🌐 **Live Demo:** [https://hr-agentic-ai-gdg.vercel.app/](https://hr-agentic-ai-gdg.vercel.app/)

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi)
![React](https://img.shields.io/badge/Frontend-React%2018-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/Language-TypeScript-3178C6?logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Build-Vite-646CFF?logo=vite&logoColor=white)
![Tailwind](https://img.shields.io/badge/Styling-Tailwind%20CSS-06B6D4?logo=tailwindcss&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/ORM-SQLAlchemy%202.0-D71F00)
![Supabase](https://img.shields.io/badge/DB%20%26%20Auth-Supabase-3ECF8E?logo=supabase&logoColor=white)
![Gemini](https://img.shields.io/badge/LLM-Gemini%20%7C%20Groq%20%7C%20Anthropic-4285F4?logo=google)
![Platform](https://img.shields.io/badge/Deploy-Vercel%20%2B%20Railway%20%2B%20Supabase-lightgrey)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-hr--agentic--ai--gdg.vercel.app-000000?logo=vercel&logoColor=white)](https://hr-agentic-ai-gdg.vercel.app/)

---

## 📋 Table of Contents

- [Project Overview](#-project-overview)
- [Technology Stack](#️-technology-stack)
- [User Roles](#-user-roles)
- [Core Engines](#-core-engines)
- [Claim Verification Map](#-claim-verification-map)
- [Pipeline Architecture](#-pipeline-architecture)
- [Configuration](#️-configuration)
- [Responsible AI & Guardrails](#️-responsible-ai--guardrails)
- [Testing & Validation](#-testing--validation)
- [System Architecture](#-system-architecture)
- [How to Run](#-how-to-run)
- [Project Structure](#-project-structure)
- [Calibration & Tuning](#-calibration--tuning)
- [Known Limitations](#️-known-limitations)
- [Troubleshooting](#-troubleshooting)
- [Potential Applications](#-potential-applications)
- [Team](#-team)

---

## 📌 Project Overview

First-round screening is slow, inconsistent, and easy to bias. Resumes are full of claims ("led a team of 5", "built a production ML pipeline") that nobody has time to probe, and most AI interview tools produce a score with no way to check *why*. ClaimVerify AI closes both gaps:

1. **Claim-driven interviewing**: a resume is parsed once into a structured profile with up to 15 ranked claims. The interview plan prioritises those claims and the biggest gaps against the job description.
2. **Evidence-linked scoring**: every claim status and every rubric score points back to a quote from the candidate's answer. Recruiters can audit the result instead of trusting a black-box number.

### 🎯 Objectives

- Let a recruiter go from **job → resume → interview link → report** in a few steps
- Run an adaptive, one-question-at-a-time **text interview** through a single-use, expiring portal link (no candidate account needed)
- Verify resume claims live and show their status on a **Claim Verification Map**
- Keep the LLM on a short leash: **Python code, not the model**, decides claim statuses, scoring, budgets, and permissions
- Minimise bias by sending the evaluator a **redacted profile** (no name, contact, gender cues, institutions, or real employer names)
- Stay usable on **free-tier AI providers** through token budgets, caching, and provider fallback chains
- Give the platform team an **admin panel** for usage, token consumption, and account control

---

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Backend API | FastAPI + Uvicorn (Python 3.12) |
| Frontend | React 18 + TypeScript + Vite |
| Styling / UI | Tailwind CSS (glassmorphism design), Framer Motion, Lucide icons |
| Data fetching & forms | TanStack Query, Axios, React Hook Form + Zod |
| Charts | Recharts |
| ORM & validation | SQLAlchemy 2.0, Pydantic v2 |
| Database & Auth | Supabase PostgreSQL + Row-Level Security + Storage (SQLite + local dev auth as the zero-cost fallback) |
| LLM providers | Provider-agnostic router: Gemini, Groq, OpenRouter, Anthropic, Ollama, plus a `FakeAIProvider` for tests and demos |
| Resume parsing | pdfplumber, pypdf, python-docx |
| Token accounting | tiktoken |
| Rate limiting | slowapi |
| Auth tokens | PyJWT (Supabase JWTs, plus HMAC tokens for local dev) |
| Report export | reportlab |
| Testing & lint | pytest, ruff (backend); Vitest + Testing Library (frontend) |
| Deployment | Vercel (frontend), Railway (backend), Supabase (database, auth, storage) |

---

## 👥 User Roles

| Role | Who | Authentication | Scope |
|---|---|---|---|
| **Platform Admin** | The platform team | Supabase Auth + `platform_admin` role | Platform metrics, accounts, settings, token usage. No access to interview transcripts or resumes. |
| **Company Owner** | First user to register a company | Supabase Auth | Everything inside their company, including team and usage |
| **HR Manager** | Company member | Supabase Auth | Jobs, candidates, interviews, reports, team view |
| **Recruiter** | Company member | Supabase Auth | Candidates, interviews, reports (no team or company settings) |
| **Candidate** | Person being interviewed | **No account.** Single-use, expiring link token | Only their own interview session |

---

## 🎯 Core Engines

### 1️⃣ Resume & Job Intelligence
**Input:** resume (PDF / DOCX) + job description

- Files are validated (type, size, page count, DOCX zip-bomb guard) and parsed **once**; the cleaned text is section-aware truncated before being sent to a model.
- `profile_extractor` produces a structured profile: skills, experience, projects, education, and up to **15 ranked claims**. Python (not the LLM) computes `years_experience` and employment gaps of 6+ months.
- `jd_agent` normalises competency weights to `1.0` and computes candidate skill gaps. Job descriptions are **SHA-256 hashed**, so re-analysing an unchanged JD costs zero tokens.

### 2️⃣ Interview Engine
**Input:** structured profile + analysed job + interview plan

- `planner` builds **4–8 assessment areas**, with a warm-up first, the top 3 claims covered, the biggest JD gap covered, protected topics filtered, and turn caps set.
- `interviewer_evaluator` makes **one merged LLM call per turn**: it writes the next question *and* evaluates the previous answer against the rubric. It checks that cited quotes appear verbatim in the answer, and flags suspected prompt injection.
- `controller` is a **deterministic finite-state machine** (`WARMUP → TOPIC → FOLLOW_UP → CLARIFY → NEXT_TOPIC → WRAP_UP`) that decides what happens next. A claim that needs clarification always gets one chance before the interview moves on.

### 3️⃣ Claim Verification & Reporting
**Output:** an auditable report for the recruiter

- `claim_engine` applies strict rules to every status change the model proposes (see below).
- `reporter` computes competency scores in Python (`25 × weighted mean` of 0–4 answer scores) with confidence bands, then attaches verified quote citations.
- Reports are **advisory only**; the final hiring decision is recorded by the recruiter.

Other platform features: candidate comparison (2–4 candidates for one job), recruiter dashboard & analytics, team invites, in-app notifications, candidate data-deletion requests, and an admin panel.

---

## 🗺️ Claim Verification Map

Every claim from the resume is tracked through four states:

| Status | Meaning | Rule enforced by Python |
|---|---|---|
| **UNVERIFIED** | Not yet probed | Default state for every extracted claim |
| **VERIFIED** | Supported by specific evidence | Needs a quote found **verbatim** in the answer, **≥ 2 distinct signals**, a non-vague answer, and `< 0.8` Jaccard overlap with the resume statement (so a simple restatement doesn't count) |
| **WEAK** | Evidence is thin | Any proposed `VERIFIED` that fails the checks is downgraded here |
| **CONTRADICTION** (shown as *Needs clarification*) | Answer conflicts with the resume | Needs verified quotes from **both** the resume and the answer, an explanation, and a prior clarification attempt (`clarification_count >= 1`); otherwise it stays `WEAK` with `needs_clarification = true` |

The LLM only *proposes* a status. `apply_claim_rules()` decides.

---

## 🤖 Pipeline Architecture

### Setup Pipeline (per candidate):
```
Resume (PDF/DOCX) → File validation (type · size · pages · zip-bomb guard)
→ Text extraction (pdfplumber → pypdf fallback) + section-aware truncation
→ Profile Extractor (LLM, once) → structured profile + ≤15 ranked claims
→ Python post-processing (years of experience, employment gaps)
→ JD Analyzer (hash-cached) → competency weights + skill gaps
→ Interview Planner → 4–8 areas, claim priorities, question seeds
→ Single-use expiring portal link (token rotation invalidates old links)
```

### Interview Pipeline (per turn):
```
Candidate answer → Redacted profile view (no PII, employers → "Company A/B/…")
→ Context Builder (priority trimming, < 3,000 input tokens)
→ Interviewer-Evaluator (1 merged LLM call: next question + rubric + claim proposals)
→ Quote verification + protected-topic filter + injection flag
→ Claim Engine (deterministic status transitions)
→ Controller (deterministic next action: follow-up / clarify / next topic / wrap-up)
→ Token Budget Gates → next question  |  budget or time exhausted → WRAP_UP
```

### Report Pipeline:
```
Completed (or budget-limited) interview → Deterministic competency scoring
→ Confidence bands (low < 2 · medium 2–3 · high ≥ 4)
→ Narrative with verified quote citations → Report (advisory notice)
→ Recruiter decision + optional export
```

---

## ⚙️ Configuration

### Backend (`backend/.env`, loaded by `app/core/config.py`)
| Setting | Default | Why |
|---|---|---|
| `APP_ENV` | `development` | Environment name; `LOCAL_DEV_AUTH` is **rejected** when this is `production` |
| `DATABASE_URL` | `sqlite:///./dev.db` | SQLite for dev/tests, or a Supabase pooler PostgreSQL URL |
| `SUPABASE_URL` / `SUPABASE_SERVICE_ROLE_KEY` | — | Supabase project and server-side key (backend only) |
| `SUPABASE_JWT_ISSUER` / `SUPABASE_JWKS_URL` / `SUPABASE_JWT_SECRET` | — | JWT verification for Supabase Auth |
| `SUPABASE_STORAGE_BUCKET` | `resumes` | Private bucket for uploaded resumes |
| `LOCAL_DEV_AUTH` | `false` | Offline dev login. **Must be `false` in production** |
| `LOCAL_STORAGE_DIR` | `./local_storage` | Local file storage when Supabase Storage isn't used |
| `ALLOWED_ORIGINS` | `http://localhost:5173` | CORS allow-list (comma separated) |
| `PORTAL_BASE_URL` | `http://localhost:5173` | Base URL used when building candidate portal links |
| `RATE_LIMIT_DEFAULT` | `60/minute` | Global per-client rate limit |

### AI providers & fallback chains
| Setting | Default | Why |
|---|---|---|
| `GEMINI_API_KEY` / `GROQ_API_KEY` / `OPENROUTER_API_KEY` / `ANTHROPIC_API_KEY` | — | Provider keys; leave blank for providers you don't use |
| `OLLAMA_BASE_URL` | — | Optional local model endpoint |
| `AI_FAKE_PROVIDER` | `false` (`true` in `.env.example`) | Deterministic fake provider for offline demos and tests |
| `AI_PROVIDER_CHAIN_EXTRACTION` | `groq_small,gemini_flash` | Provider order for resume extraction |
| `AI_PROVIDER_CHAIN_JD` | `groq_small,gemini_flash` | Provider order for JD analysis |
| `AI_PROVIDER_CHAIN_PLAN` | `gemini_flash,groq_large` | Provider order for interview planning |
| `AI_PROVIDER_CHAIN_TURN` | `gemini_flash,groq_large` | Provider order for each interview turn |
| `AI_PROVIDER_CHAIN_REPORT` | `gemini_flash,groq_large` | Provider order for report narrative |

The router tries each provider in order, uses a **circuit breaker** (opens after 3 failures for 60 s) to skip unhealthy providers, and repairs JSON wrapped in code fences or commentary.

### Limits, retention & budgets
| Setting | Default | Why |
|---|---|---|
| `MAX_UPLOAD_MB` | `5` | Maximum resume file size |
| `MAX_PDF_PAGES` | `10` | Maximum PDF pages parsed |
| `RESUME_RETENTION_DAYS` | `90` | How long uploaded resumes are kept |
| `RAW_TEXT_RETENTION_DAYS` | `30` | How long raw extracted text is kept |
| `DEFAULT_INTERVIEW_TOKEN_BUDGET` | `60000` | Per-interview cap; hitting it forces `WRAP_UP` and marks the report "limited evidence" |
| `COMPANY_MONTHLY_TOKEN_BUDGET` | `300000` | Per-company monthly cap (80% / 100% notifications, 10% grace to finish active interviews) |
| `GLOBAL_DAILY_TOKEN_CAP` | `400000` | Platform-wide daily cap |

### Frontend (`frontend/.env`)
| Setting | Default | Why |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` | Backend API base URL |
| `VITE_SUPABASE_URL` / `VITE_SUPABASE_ANON_KEY` | — | Supabase client (public anon key only) |
| `VITE_DEV_AUTH` | `false` | Offline dev login; pair with backend `LOCAL_DEV_AUTH` |

> **Never** put the Supabase service-role key or any AI provider key in `frontend/`.

### Token budget gates (`services/token_usage_manager.py`)
1. Global kill switch (`platform_settings.ai_enabled`)
2. Global daily cap
3. Company monthly cap
4. Per-user daily cap
5. Per-interview cap

---

## 🛡️ Responsible AI & Guardrails

Hiring is a high-stakes domain, so several layers keep the AI honest and the process fair:

- **Deterministic guardrails** — claim statuses, rubric aggregation, interview flow, budgets, and tenant permissions are enforced in plain Python. The LLM proposes; the code disposes.
- **Redacted evaluation view** — `redactor.py` strips email, phone, URLs, names, pronouns, and institution names, and replaces employers with `Company A/B/…` before any evaluation call.
- **Verbatim evidence rule** — a quote that doesn't appear word-for-word in the candidate's answer is rejected, so scores can't point to invented evidence.
- **Protected-topic filter** — planned and generated questions are screened so protected topics are not asked.
- **Prompt-injection flag** — answers that try to instruct the interviewer are flagged by the evaluator.
- **Consent & disclosure** — the portal shows an AI disclosure and requires consent before the interview can start (`start` is blocked with `403` until consent is given).
- **Advisory reports** — every report carries an advisory notice; the recruiter makes and records the decision.
- **Tenant isolation** — PostgreSQL Row-Level Security plus API-level checks; cross-tenant requests return `404`. `rls/verify_isolation.sql` is included to check it.
- **Candidate rights** — candidates can submit a data-deletion request from the portal.

---

## 📊 Testing & Validation

| Test | Method | Result |
|---|---|---|
| Claim engine & controller | Unit tests over `apply_claim_rules()` and `decide_next_action()` | Status transitions and interview state machine behave as specified |
| Token budgets | Unit tests over the five budget gates | Caps enforce `WRAP_UP` and notifications correctly |
| Resume parser corpus | Real PDF/DOCX fixtures plus bad inputs | Clean errors on unsupported or malformed files, no unhandled exceptions |
| Provider handling | Gemini provider unit tests | Request and response handling covered |
| Security & isolation | Auth and cross-tenant tests | Unauthenticated access blocked, other tenants' data returns `404` |
| AI golden eval | Fixed cases run through the agent pipeline | Output stays consistent with expected claim and score behaviour |
| Integration E2E | Full workflow through the API | Job → resume → plan → link → interview → report |
| Resilience & admin | Provider failure and admin actions | Fallbacks work; suspension is enforced immediately |
| Team invites | Invite flow tests | Members join the right company with the right role |
| Live HTTP SQA | `backend/tests/sqa_live_e2e.py` against a running server | Nine scenarios recorded in `docs/sqa/SQA_REPORT.md` |
| Frontend | Vitest + Testing Library | Claim map rendering, landing page, portal consent gate, expired-link UX |

Run the suites with:
```bash
# Backend (offline, no API keys needed)
cd backend
pytest tests -v

# Lint
ruff check --config pyproject.toml app main.py

# Frontend
cd frontend
npm test
npm run build
```

The SQA report dated 2026-12-05 records the backend and frontend suites passing. See [`docs/sqa/SQA_REPORT.md`](docs/sqa/SQA_REPORT.md) for full results.

---

## 🏗️ System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│             React 18 + Vite SPA (Tailwind, glassmorphism)         │
│   Public site · Recruiter app · Candidate portal · Admin panel    │
└───────────────────────────────┬──────────────────────────────────┘
                                 │  REST (Axios + TanStack Query)
                        FastAPI routers
   ┌──────────┬──────────┬────────┴───┬───────────┬───────────┐
   │ auth     │ jobs     │ resumes    │ interviews│ portal    │
   │ users    │ candidates│ reports   │ analytics │ admin     │
   └──────────┴──────────┴─────┬──────┴───────────┴───────────┘
                               │
                         Service layer
        (resume parser · JD analyzer · interview · reports ·
         token usage manager · storage · notifications)
                               │
       ┌───────────────────────┼────────────────────────┐
       │                       │                        │
   AI Agents              SQLAlchemy 2.0          Storage service
 (extractor · planner     ┌────────────┐          (Supabase Storage
  interviewer-evaluator   │ PostgreSQL │           or local folder)
  claim engine ·          │ + RLS      │
  controller · reporter)  │ (SQLite in │
       │                  │  dev)      │
  Provider router         └────────────┘
 Gemini · Groq · OpenRouter · Anthropic · Ollama · Fake
```

---

## 🚀 How to Run

### Option A: Local offline demo (recommended for first run)
```bash
git clone https://github.com/Syed-Huzaifa-Nazim/HR-Agentic-AI.git
cd HR-Agentic-AI
```

**Backend**
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
cp .env.example .env            # Windows PowerShell: copy .env.example .env
```
In `backend/.env`, set:
```
LOCAL_DEV_AUTH=true
AI_FAKE_PROVIDER=true
```
Then start the API:
```bash
uvicorn main:app --reload --port 8000
```

**Frontend** (new terminal)
```bash
cd frontend
npm install
cp .env.example .env            # Windows PowerShell: copy .env.example .env
```
In `frontend/.env`, set `VITE_DEV_AUTH=true`, then:
```bash
npm run dev
```

Open **http://localhost:5173** for the app. The API docs are served by FastAPI at **http://localhost:8000/docs**.

> **Windows PowerShell tip:** if `npm` is blocked by the script execution policy, use `npm.cmd` instead.

### Option B: Real providers + Supabase
1. Create a Supabase project and apply the SQL files in `backend/app/database/migrations/` in order (`001_core.sql` through `006_invites.sql`).
2. Fill in the Supabase and AI provider keys in `backend/.env`, set `LOCAL_DEV_AUTH=false` and `AI_FAKE_PROVIDER=false`.
3. Fill in the `VITE_*` values in `frontend/.env` and set `VITE_DEV_AUTH=false`.
4. Optionally load `backend/app/database/seed/demo.sql` for demo data.

### Deployment
The frontend is deployed at **[https://hr-agentic-ai-gdg.vercel.app/](https://hr-agentic-ai-gdg.vercel.app/)**.

Frontend on **Vercel** (root `frontend/`), backend on **Railway** (root `backend/`, start command `uvicorn main:app --host 0.0.0.0 --port $PORT --workers 1`, health check `/health`), database, auth and storage on **Supabase**. Set `ALLOWED_ORIGINS` to the exact Vercel origin. See [`docs/deployment/DEPLOYMENT_GUIDE.md`](docs/deployment/DEPLOYMENT_GUIDE.md).

### API overview

| Area | Endpoints (prefix omitted) | Purpose |
|---|---|---|
| Health | `GET /health`, `GET /health/deep` | Liveness and dependency checks |
| Auth | `POST /complete-registration`, `GET /me`, `GET /invites`, `POST /logout`, `POST /dev-login` | Registration, session, dev login |
| Jobs | `POST /`, `GET /`, `GET/PATCH/DELETE /{id}`, `POST /{id}/analyze` | Job positions and JD analysis |
| Resumes | `POST /upload`, `GET /{id}`, `GET /{id}/status`, `POST /{id}/reprocess`, `DELETE /{id}` | Upload, parse status, reprocess |
| Candidates | `POST /`, `GET /`, `GET/PATCH/DELETE /{id}` | Candidate records |
| Interviews | `POST /`, `GET /`, `POST /compare`, `POST /{id}/link`, `GET /{id}/claims`, `PATCH /{id}/decision`, `POST /{id}/cancel` | Plan, link, claims, decision |
| Reports | `GET /summary`, `GET /{id}`, `POST /{id}/regenerate`, `GET /{id}/export` | Reports and export |
| Portal | `GET /{token}`, `POST /{token}/consent`, `/start`, `/answer`, `/end`, `/deletion-request`, `GET /{token}/state` | Candidate interview session |
| Analytics / Notifications / Users / Companies | dashboards, notification feed, profile and usage, team management | Supporting features |
| Admin | dashboard, companies, users, interviews, analytics, token usage, AI errors, system health, settings, activity | Platform administration |

Full details: [`docs/api/API_DOCUMENTATION.md`](docs/api/API_DOCUMENTATION.md).

---

## 📁 Project Structure

```
HR-Agentic-AI/
├── README.md
├── PROJECT_BLUEPRINT.md            # Single source of truth: product, architecture, phases
├── docs/                           # ai/ · api/ · architecture/ · database/ · deployment/ · development/ · sqa/
├── backend/
│   ├── main.py                     # FastAPI entrypoint
│   ├── requirements.txt · pyproject.toml · runtime.txt · .env.example
│   ├── tests/
│   │   ├── unit/                   # Claim engine, controller, token budgets, parser corpus, Gemini
│   │   ├── integration/            # E2E workflow, resilience & admin, team invites
│   │   ├── security/               # Auth and tenant isolation
│   │   ├── ai_eval/                # Golden evaluation
│   │   └── sqa_live_e2e.py         # Live HTTP SQA session
│   └── app/
│       ├── agents/                 # profile_extractor · jd_agent · planner · interviewer_evaluator
│       │   │                       # claim_engine · controller · reporter · redactor · context_builder
│       │   └── providers/          # gemini · groq · openrouter · anthropic · ollama · fake · router
│       ├── api/                    # deps.py + routes/ (auth, jobs, resumes, candidates, interviews, ...)
│       ├── core/                   # config · security · errors · rate_limit · logging
│       ├── database/               # session.py · migrations/ (001–006) · rls/ · seed/
│       ├── models/                 # SQLAlchemy models (core, candidate, interview, ledger, invite)
│       ├── prompts/                # Versioned prompts: extractor · jd · planner · turn · report
│       ├── schemas/                # api.py + ai/ (plan, profile, turn, report, jd)
│       ├── services/               # resume_parser · jd_analyzer · interview · report · token_usage · storage ...
│       └── utils/                  # file_validation · text_clean · tokenizers · ids · time
└── frontend/
    ├── package.json · vite.config.ts · tailwind.config.ts · vercel.json · .env.example
    └── src/
        ├── pages/                  # public · auth · app (dashboard, jobs, candidates, interviews, report, compare) · portal · admin
        ├── components/             # claims/ClaimMap · infographics · ui (Glass, Motion) · __tests__
        ├── layouts/                # Public · App · Candidate · Admin
        ├── services/               # apiClient · auth · candidate · interview · admin · supabaseClient
        ├── context/                # AuthContext · ToastContext
        ├── hooks/                  # useInterviewPolling
        └── routes.tsx · main.tsx
```

---

## 🎯 Calibration & Tuning

- **Claims never reach `VERIFIED`** — the rules are intentionally strict (verbatim quote, ≥ 2 signals, non-vague answer). Check `ALLOWED_SIGNALS` in `schemas/ai/turn.py` and the thresholds in `agents/claim_engine.py` before loosening anything.
- **Interviews end too early or run too long** — adjust `min_turns` / `max_turns` in the plan and the transitions in `agents/controller.py`.
- **Free-tier quota runs out** — lower `DEFAULT_INTERVIEW_TOKEN_BUDGET`, or reorder the `AI_PROVIDER_CHAIN_*` lists so the cheaper or higher-quota provider comes first.
- **Resume sections come out mostly empty** — add the missing heading variants to `SECTION_HEADINGS` in `services/resume_parser.py`.
- **Prompts** live in `backend/app/prompts/*.v1.txt`; update `docs/ai/PROMPT_ENGINEERING.md` when you change them.
- **Docs stay in sync** — update the matching file under `docs/` whenever endpoints, schemas, prompts, or limits change.

---

## ⚠️ Known Limitations

- **Advisory only.** Scores and claim statuses support a recruiter's judgment and should never be the sole basis for a hiring decision.
- **Text interviews only.** There is no voice or video analysis in this version.
- **Scores are not validated** against human interviewers.
- **Resume quality matters.** Scanned PDFs without a text layer, heavily designed layouts, and very long resumes (over the page cap) can reduce extraction quality.
- **Free-tier limits apply.** Provider rate limits and quotas change often; re-check them before demos or onboarding real customers. Free hosting can cold-start, so the frontend shows "Waking up the server…" and retries `/health`.
- **No payments or billing.** Quotas are enforced through token budgets only.
- **Browser walkthrough not completed.** The SQA report records the interactive Chrome walkthrough as blocked pending remote-debugging approval; the API and component tests passed.
- **Fake provider is not real AI.** `AI_FAKE_PROVIDER=true` returns deterministic output for testing and demos only.

---

## 🔧 Troubleshooting

| Problem | Solution |
|---|---|
| PowerShell blocks `npm` | Use `npm.cmd` (for example `npm.cmd run dev`) |
| Backend refuses to start with `LOCAL_DEV_AUTH cannot be enabled in production` | Set `LOCAL_DEV_AUTH=false`, or set `APP_ENV=development` for local work |
| `401` on every request | Check `VITE_DEV_AUTH` and `LOCAL_DEV_AUTH` match for local mode, or verify Supabase JWT settings in production |
| CORS errors in the browser | Set `ALLOWED_ORIGINS` to the exact frontend origin (no trailing slash) |
| Resume upload returns `413` or `415` | File exceeds `MAX_UPLOAD_MB`, or the type isn't PDF/DOCX |
| Resume stuck before `ready` | Poll `/resumes/{id}/status`; use `/reprocess` after fixing provider keys |
| AI requests fail or return nothing | Check provider keys and chains; with no keys, enable `AI_FAKE_PROVIDER=true` for local work |
| Interview ends early with "limited evidence" | The per-interview, company, or global token budget was hit; raise the cap or check usage in the admin panel |
| Frontend shows "Waking up the server…" | Free hosting cold start; it retries `/health` automatically |
| Candidate link says expired or invalid | Links are single-use and expiring; rotating a link invalidates the old one, so issue a fresh link |

---

## 🌍 Potential Applications

- **Recruitment teams** — consistent, evidence-backed first-round screening at volume
- **Staffing & hiring agencies** — a shared platform with strict per-company data isolation
- **Universities & career services** — structured screening for internships and placement drives
- **Startups without a dedicated HR team** — a first interview they can audit instead of trusting a score
- **HR-tech builders** — a reference architecture for putting deterministic guardrails around LLM agents

---

## 👨‍💻 Team

| Name | Role |
|---|---|
| **Syed Huzaifa Nazim** | Team Member |
| **Hamza Asif** | Team Member |
| **Muhammad Basit Memon** | Team Member |
| **Muhammad Unais** | Team Member |

[![GitHub](https://img.shields.io/badge/GitHub-Syed--Huzaifa--Nazim-black?style=flat-square&logo=github)](https://github.com/Syed-Huzaifa-Nazim)

---
