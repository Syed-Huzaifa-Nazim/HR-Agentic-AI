-- 006_invites.sql
-- Team invitations for emails that have no account yet, plus a missing company_members column.

-- The ORM model (CompanyMember.invited_email) writes this column, but 001_core.sql never created it.
alter table public.company_members add column if not exists invited_email text;

create table if not exists public.company_invites (
  id uuid primary key default gen_random_uuid(),
  company_id uuid not null references public.companies(id) on delete cascade,
  email text not null,
  role text not null check (role in ('hr_manager','recruiter')),
  status text not null default 'pending' check (status in ('pending','accepted','revoked')),
  invited_by uuid references public.profiles(id),
  created_at timestamptz not null default now(),
  accepted_at timestamptz,
  unique (company_id, email)
);
create index if not exists idx_company_invites_company_id on public.company_invites (company_id);
create index if not exists idx_company_invites_email on public.company_invites (email);

-- Accessed only by the backend (service role). No policies => not readable through the Supabase client API.
alter table public.company_invites enable row level security;
