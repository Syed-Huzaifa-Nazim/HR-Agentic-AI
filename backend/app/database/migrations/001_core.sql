-- 001_core.sql: Core identities, companies, jobs, candidates, resumes, and profiles

create extension if not exists "pgcrypto";

create or replace function public.set_updated_at() returns trigger
language plpgsql as $$
begin
  new.updated_at = now();
  return new;
end
$$;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text,
  platform_role text not null default 'user' check (platform_role in ('user','platform_admin')),
  status text not null default 'active' check (status in ('active','suspended')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles (id, full_name)
  values (new.id, coalesce(new.raw_user_meta_data->>'full_name', ''));
  return new;
end
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.handle_new_user();

create table if not exists public.companies (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  slug text not null unique,
  status text not null default 'active' check (status in ('active','suspended')),
  plan text not null default 'free',
  monthly_token_budget integer not null default 300000,
  max_resumes integer not null default 100,
  created_by uuid references public.profiles(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.company_members (
  id uuid primary key default gen_random_uuid(),
  company_id uuid not null references public.companies(id) on delete cascade,
  user_id uuid not null references public.profiles(id) on delete cascade,
  role text not null check (role in ('owner','hr_manager','recruiter')),
  status text not null default 'active' check (status in ('active','invited','disabled')),
  created_at timestamptz not null default now(),
  unique (company_id, user_id)
);
create index if not exists idx_company_members_user_id on public.company_members (user_id);

create table if not exists public.job_positions (
  id uuid primary key default gen_random_uuid(),
  company_id uuid not null references public.companies(id) on delete cascade,
  created_by uuid references public.profiles(id),
  title text not null,
  description text not null,
  required_skills jsonb not null default '[]',
  difficulty text not null default 'mid' check (difficulty in ('junior','mid','senior')),
  jd_analysis jsonb,
  jd_hash text,
  status text not null default 'open' check (status in ('open','archived')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists idx_job_positions_company_status on public.job_positions (company_id, status);

create table if not exists public.candidates (
  id uuid primary key default gen_random_uuid(),
  company_id uuid not null references public.companies(id) on delete cascade,
  created_by uuid references public.profiles(id),
  full_name text not null,
  email text,
  phone text,
  status text not null default 'new',
  deleted_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists idx_candidates_company_created on public.candidates (company_id, created_at desc);
create index if not exists idx_candidates_company_email on public.candidates (company_id, email);

create table if not exists public.resumes (
  id uuid primary key default gen_random_uuid(),
  company_id uuid not null references public.companies(id) on delete cascade,
  candidate_id uuid not null references public.candidates(id) on delete cascade,
  storage_path text not null,
  original_filename text not null,
  mime_type text not null,
  size_bytes integer not null,
  sha256 text not null,
  parse_status text not null default 'uploaded'
    check (parse_status in ('uploaded','validating','parsing','extracting','ready','failed','needs_ocr')),
  parse_error text,
  raw_text text,
  token_estimate integer,
  created_at timestamptz not null default now(),
  unique (candidate_id, sha256)
);
create index if not exists idx_resumes_company on public.resumes (company_id);

create table if not exists public.candidate_profiles (
  id uuid primary key default gen_random_uuid(),
  company_id uuid not null references public.companies(id) on delete cascade,
  candidate_id uuid not null references public.candidates(id) on delete cascade,
  resume_id uuid not null unique references public.resumes(id) on delete cascade,
  profile_json jsonb not null,
  redacted_profile_json jsonb not null,
  model text,
  prompt_version text,
  created_at timestamptz not null default now()
);
create index if not exists idx_candidate_profiles_candidate on public.candidate_profiles (candidate_id);
