# End-to-End SQA Report — ClaimVerify AI MVP

**Date:** 2026-12-05
**Scope:** Backend API, AI Agent & Claim Verification Engine, Resume Parser, Security & Tenant Isolation, Token Budgets, Frontend Build & Component Tests, and Live HTTP End-to-End SQA.

---

## 1. Automated Verification Summary (2x Verified After Final Edits)

| Suite | Command | Result | Scope |
|---|---|---|---|
| Backend Lint | `ruff check --config backend/pyproject.toml backend/app backend/main.py` | **PASS** (0 errors) | E, F, I rules across all backend source files |
| Backend Tests | `pytest backend/tests -v` | **PASS** (20/20 passed in 13.14s) | Unit (11), Security (3), AI Golden Eval (1), Integration E2E (2), Resilience & Admin (1), Resume Corpus (4) — executed with `AI_FAKE_PROVIDER=true` and `LOCAL_DEV_AUTH=true` on isolated SQLite DBs |
| Frontend Build | `npm.cmd run build` (`tsc -b && vite build`) | **PASS** (0 TS errors, built in 14.66s) | Full TypeScript strict check and Vite production bundle |
| Frontend Tests | `npm.cmd test` (`vitest run`) | **PASS** (4/4 passed in 6.19s) | `ClaimMap` 4-state rendering & evidence drawer, `HomePage` landing render, `PortalPage` consent gate & expired-link UX |

---

## 2. Live HTTP End-to-End SQA Session (`backend/tests/sqa_live_e2e.py`)

Executed against a live Uvicorn server (`http://127.0.0.1:8011`) with isolated SQLite DB and local storage:

| Case ID | Area | Scenario | Result | Latency | Notes |
|---|---|---|---|---:|---|
| SQA-01 | Infra | `GET /health` liveness | PASS | 9 ms | `version=1.0.0` |
| SQA-02 | Security | CORS allow-list (`http://localhost:5173` vs unknown origin) | PASS | 3 ms | Allowed origin echoed; unknown origin blocked |
| SQA-03 | Auth | Unauth 401 -> dev-login -> company bootstrap -> duplicate 409 | PASS | 61 ms | Workspace created cleanly |
| SQA-04 | Jobs | Job create -> JD analyze -> repeated analyze hash cache | PASS | 1621 ms | 0 extra AI calls on cached JD |
| SQA-05 | Resumes | `.exe` 415 rejection -> PDF upload 202 -> poll `ready` -> claims extracted | PASS | 391 ms | 3 structured claims extracted |
| SQA-06 | Planning | Create interview -> issue link -> rotate link -> old link returns 404 | PASS | 139 ms | Previous token invalidated |
| SQA-07 | Portal | Consent gate (start blocked 403 pre-consent) -> start -> 4-turn completion | PASS | 350 ms | Completed smoothly |
| SQA-08 | Reports | Claim Verification Map (`VERIFIED` present), report score `73.58`, recruiter decision | PASS | 59 ms | Advisory notice present |
| SQA-09 | Governance | Cross-tenant 404 isolation, Admin dashboard & tokens (`12,517` tokens), suspend -> 403 -> reactivate -> 200 | PASS | 228 ms | Suspension enforced immediately |

### Live Serving & Browser UI Check
- **Live HTTP Serving (`127.0.0.1:5173` & `127.0.0.1:8000`):** Verified `HTTP 200` on Vite SPA index and `{"status":"ok"}` on FastAPI `/health`.
- **Interactive Chrome Browser Walkthrough:** **Blocked** — `chrome_devtools` MCP `list_pages` timed out awaiting user approval of Chrome remote debugging (`chrome://inspect/#remote-debugging`). Re-run once Chrome remote debugging is approved.

---

## 3. Defects Found and Resolved During Verification & SQA

1. **Missing `email-validator` dependency for `EmailStr`:** Added `pydantic[email]>=2.9.0,<3.0.0` to `backend/requirements.txt` and installed in `backend/.venv`.
2. **Offline `tiktoken` network stall:** `tiktoken.get_encoding("cl100k_base")` blocked when offline in sandbox; added `APP_ENV=test` / 1.5s thread timeout guard in `backend/app/utils/tokenizers.py` with immediate heuristic fallback.
3. **SQLite naive vs UTC-aware datetime comparison:** Fixed `TypeError` in `backend/app/services/token_usage_manager.py` (`build_usage_report`) using `ensure_utc(r.created_at)`.
4. **Report disclaimer wording vs golden forbidden-word gate:** Adjusted `backend/app/agents/reporter.py` limitation text so `"dishonest"` never appears even as a substring (`"not a finding of bad faith"`).
5. **Reserved `.test` TLD rejected by `email-validator`:** Discovered during `SQA-03` that `email-validator` rejects `.test` domains unless explicitly allowed; updated SQA fixtures to RFC 2606 `@example.com` and noted UX recommendation below.
6. **Code hygiene (`ruff`):** Removed unused `resume_ok` in `claim_engine.py`, added missing `Optional` imports in `redactor.py` and `auth_service.py`, and renamed ambiguous loop variables `l` -> `log_entry`.
