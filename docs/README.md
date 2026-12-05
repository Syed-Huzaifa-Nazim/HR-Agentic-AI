# Documentation Index

## Purpose
Central index for system architecture, database schema, REST API contracts, AI agent/prompt/token engineering, deployment, development roadmap, and SQA verification.

## Folder Structure
- `architecture/SYSTEM_ARCHITECTURE.md` — High-level architecture, auth flows, decisions D1–D15
- `database/DATABASE_SCHEMA.md` — Tables, RLS policies, storage bucket, retention
- `api/API_DOCUMENTATION.md` — REST endpoint catalog, error codes, representative payloads
- `ai/AI_AGENT_ARCHITECTURE.md` — Agent components, deterministic claim engine, controller FSM
- `ai/PROMPT_ENGINEERING.md` — Prompt versioning, injection defense, golden evaluation gates
- `ai/TOKEN_MANAGEMENT.md` — Tokenization, 5-scope budgets, context layout, shadow costs
- `deployment/DEPLOYMENT_GUIDE.md` — Supabase + Railway + Vercel setup and troubleshooting
- `development/DEVELOPMENT_ROADMAP.md` — 17-phase implementation status
- `sqa/SQA_REPORT.md` — End-to-end SQA test plan, execution results, and product recommendations

## Technologies
Markdown + Mermaid diagrams, synchronized with `PROJECT_BLUEPRINT.md`.

## Installation & How to Run
Docs require no build step; refer to `../backend/README.md` and `../frontend/README.md` to run code.

## Environment Variables & Dependencies
None for documentation; see individual app READMEs.

## Development Guidelines
Update the corresponding doc in `docs/` in the same change whenever an endpoint, table, prompt, or budget limit changes.

## Troubleshooting
See `deployment/DEPLOYMENT_GUIDE.md` for production and free-tier troubleshooting.
