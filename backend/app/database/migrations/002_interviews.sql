-- 002_interviews.sql: Interviews, claims, questions, answers, evidence, scores, reports

create table if not exists public.interviews (
  id uuid primary key default gen_random_uuid(),
  company_id uuid not null references public.companies(id) on delete cascade,
  candidate_id uuid not null references public.candidates(id) on delete cascade,
  job_id uuid not null references public.job_positions(id),
  resume_id uuid not null references public.resumes(id),
  created_by uuid references public.profiles(id),
  config jsonb not null default '{}',
  plan jsonb,
  state jsonb not null default '{}',
  status text not null default 'created' check (status in
    ('created','ready','consent','in_progress','paused_ai_unavailable','completed','report_ready','abandoned','expired','cancelled')),
  access_token_hash text not null unique,
  token_expires_at timestamptz not null,
  consent_ai_at timestamptz,
  started_at timestamptz,
  completed_at timestamptz,
  token_budget integer not null default 60000,
  tokens_used integer not null default 0,
  recruiter_decision text check (recruiter_decision in ('advance','hold','decline')),
  recruiter_notes text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists idx_interviews_company_status on public.interviews (company_id, status);
create index if not exists idx_interviews_candidate on public.interviews (candidate_id);

create table if not exists public.candidate_claims (
  id uuid primary key default gen_random_uuid(),
  interview_id uuid not null references public.interviews(id) on delete cascade,
  company_id uuid not null references public.companies(id) on delete cascade,
  claim_key text not null,
  statement text not null,
  category text not null,
  importance smallint not null default 3 check (importance between 1 and 5),
  source_ref text,
  status text not null default 'UNVERIFIED'
    check (status in ('UNVERIFIED','VERIFIED','WEAK','CONTRADICTION')),
  status_reason text,
  needs_clarification boolean not null default false,
  clarification_count smallint not null default 0,
  last_question_id uuid,
  last_answer_id uuid,
  updated_at timestamptz not null default now(),
  unique (interview_id, claim_key)
);
create index if not exists idx_candidate_claims_interview_status on public.candidate_claims (interview_id, status);

create table if not exists public.interview_questions (
  id uuid primary key default gen_random_uuid(),
  interview_id uuid not null references public.interviews(id) on delete cascade,
  company_id uuid not null references public.companies(id) on delete cascade,
  seq integer not null,
  topic text,
  competency text,
  question_text text not null,
  question_type text not null check (question_type in ('warmup','behavioral','technical','situational','project','clarify','closing')),
  claim_id uuid references public.candidate_claims(id),
  is_followup boolean not null default false,
  parent_question_id uuid references public.interview_questions(id),
  asked_at timestamptz not null default now(),
  unique (interview_id, seq)
);

create table if not exists public.interview_answers (
  id uuid primary key default gen_random_uuid(),
  interview_id uuid not null references public.interviews(id) on delete cascade,
  company_id uuid not null references public.companies(id) on delete cascade,
  question_id uuid not null unique references public.interview_questions(id) on delete cascade,
  client_message_id text not null,
  answer_text text not null check (char_length(answer_text) <= 2000),
  evaluation jsonb,
  answer_score numeric(3,2),
  flags text[] not null default '{}',
  answered_at timestamptz not null default now(),
  unique (interview_id, client_message_id)
);
create index if not exists idx_interview_answers_interview on public.interview_answers (interview_id);

create table if not exists public.claim_evidence (
  id uuid primary key default gen_random_uuid(),
  claim_id uuid not null references public.candidate_claims(id) on delete cascade,
  company_id uuid not null references public.companies(id) on delete cascade,
  interview_id uuid not null references public.interviews(id) on delete cascade,
  question_id uuid references public.interview_questions(id),
  answer_id uuid references public.interview_answers(id) on delete cascade,
  evidence_quote text not null,
  signals text[] not null default '{}',
  effect text not null check (effect in ('supports','weakens','contradicts')),
  explanation text,
  created_at timestamptz not null default now()
);
create index if not exists idx_claim_evidence_claim_created on public.claim_evidence (claim_id, created_at);

create table if not exists public.competency_scores (
  id uuid primary key default gen_random_uuid(),
  interview_id uuid not null references public.interviews(id) on delete cascade,
  company_id uuid not null references public.companies(id) on delete cascade,
  competency text not null,
  score numeric(5,2) not null,
  weight numeric(4,3) not null,
  confidence text not null check (confidence in ('low','medium','high')),
  answer_ids uuid[] not null default '{}',
  evidence_summary text,
  unique (interview_id, competency)
);

create table if not exists public.interview_reports (
  id uuid primary key default gen_random_uuid(),
  interview_id uuid not null unique references public.interviews(id) on delete cascade,
  company_id uuid not null references public.companies(id) on delete cascade,
  overall_score numeric(5,2),
  band text,
  report_json jsonb not null,
  model text,
  prompt_version text,
  generated_at timestamptz not null default now()
);
create index if not exists idx_interview_reports_company_generated on public.interview_reports (company_id, generated_at desc);
