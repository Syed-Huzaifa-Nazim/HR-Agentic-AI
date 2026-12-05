# Database Schema & Security

## Migration Order
Apply scripts in `backend/app/database/migrations/` in exact numeric order on Supabase PostgreSQL:
1. `001_core.sql` — `profiles`, `companies`, `company_members`, `job_positions`, `candidates`, `resumes`, `candidate_profiles`, `handle_new_user` trigger
2. `002_interviews.sql` — `interviews`, `candidate_claims`, `interview_questions`, `interview_answers`, `claim_evidence`, `competency_scores`, `interview_reports`
3. `003_ledger.sql` — `token_usage`, `activity_logs`, `notifications`, `platform_settings`, `updated_at` triggers
4. `004_rls.sql` — Revokes `anon`, enables RLS on all public tables, creates member read policies and `platform_settings` lock
5. `005_storage.sql` — Private `resumes` bucket (5 MB cap, PDF/DOCX MIME types) and company-folder read policy

## Bootstrapping First Platform Admin
```sql
update public.profiles set platform_role = 'platform_admin' where id = '<your-auth-user-uuid>';
```

## Retention Policy
- Resume files: 90 days default (`RESUME_RETENTION_DAYS`)
- `resumes.raw_text`: 30 days default (`RAW_TEXT_RETENTION_DAYS`)
- Candidate hard delete (`DELETE /api/candidates/{id}?hard=true`): cascades DB rows and deletes Storage files.
