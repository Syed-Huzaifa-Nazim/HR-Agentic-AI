-- 003_ledger.sql: Token usage ledger, activity logs, notifications, platform settings, triggers

create table if not exists public.token_usage (
  id bigserial primary key,
  company_id uuid not null references public.companies(id) on delete cascade,
  user_id uuid,
  interview_id uuid,
  operation text not null,
  provider text not null,
  model text,
  input_tokens integer not null default 0,
  output_tokens integer not null default 0,
  estimated boolean not null default false,
  shadow_cost_usd numeric(10,6) not null default 0,
  latency_ms integer,
  success boolean not null default true,
  error_code text,
  created_at timestamptz not null default now()
);
create index if not exists idx_token_usage_company_created on public.token_usage (company_id, created_at);
create index if not exists idx_token_usage_interview on public.token_usage (interview_id);
create index if not exists idx_token_usage_created on public.token_usage (created_at);

create table if not exists public.activity_logs (
  id bigserial primary key,
  company_id uuid references public.companies(id) on delete set null,
  actor_id uuid,
  actor_type text not null default 'user' check (actor_type in ('user','candidate','system')),
  action text not null,
  entity_type text,
  entity_id uuid,
  metadata jsonb not null default '{}',
  created_at timestamptz not null default now()
);
create index if not exists idx_activity_logs_company_created on public.activity_logs (company_id, created_at desc);
create index if not exists idx_activity_logs_actor on public.activity_logs (actor_id);

create table if not exists public.notifications (
  id uuid primary key default gen_random_uuid(),
  company_id uuid not null references public.companies(id) on delete cascade,
  user_id uuid not null references public.profiles(id) on delete cascade,
  type text not null,
  title text not null,
  body text,
  link text,
  read_at timestamptz,
  created_at timestamptz not null default now()
);
create index if not exists idx_notifications_user_read_created on public.notifications (user_id, read_at, created_at desc);

create table if not exists public.platform_settings (
  key text primary key,
  value jsonb not null,
  updated_by uuid,
  updated_at timestamptz not null default now()
);

insert into public.platform_settings(key, value) values
  ('ai_enabled', 'true'::jsonb),
  ('global_daily_token_cap', '400000'::jsonb),
  ('default_interview_token_budget', '60000'::jsonb),
  ('registration_open', 'true'::jsonb)
on conflict (key) do nothing;

-- updated_at triggers
do $$
declare t text;
begin
  foreach t in array array['profiles','companies','job_positions','candidates','interviews','candidate_claims'] loop
    execute format('drop trigger if exists set_updated_at on public.%I', t);
    execute format('create trigger set_updated_at before update on public.%I for each row execute function public.set_updated_at()', t);
  end loop;
end $$;
