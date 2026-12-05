# Deployment Guide (Vercel + Railway + Supabase)

## Order of Operations
1. **Supabase:** Create project -> apply `001_core.sql` through `005_storage.sql` -> configure Auth Site URL & redirects -> promote first `platform_admin` -> copy pooled `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and JWKS URL/JWT secret.
2. **Railway (`backend/`):** Deploy from GitHub with Root Directory `backend/` -> start command `uvicorn main:app --host 0.0.0.0 --port $PORT --workers 1` -> health check `/health` -> set production env vars (`LOCAL_DEV_AUTH=false`, `AI_FAKE_PROVIDER=false`, real provider keys).
3. **Vercel (`frontend/`):** Import repo with Root Directory `frontend/` -> `npm run build` (`dist/`) -> set `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_BASE_URL`, `VITE_DEV_AUTH=false`.
4. **Update CORS & Redirects:** Set Railway `ALLOWED_ORIGINS` to the exact Vercel origin and update Supabase Auth redirect URLs.
5. **Smoke Test:** Verify `/health`, signup, company creation, resume upload, interview link, candidate portal flow, and admin token dashboard.
