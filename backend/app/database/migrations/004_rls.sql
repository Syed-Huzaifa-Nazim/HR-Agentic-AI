-- 004_rls.sql: Row Level Security defense in depth

revoke all on all tables in schema public from anon;
revoke all on all sequences in schema public from anon;

create or replace function public.is_company_member(cid uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (
    select 1 from public.company_members m
    join public.companies c on c.id = m.company_id
    where m.company_id = cid and m.user_id = auth.uid()
      and m.status = 'active' and c.status = 'active');
$$;

create or replace function public.has_company_role(cid uuid, roles text[]) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.company_members m
    where m.company_id = cid and m.user_id = auth.uid()
      and m.status = 'active' and m.role = any(roles));
$$;

create or replace function public.is_platform_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.profiles p
    where p.id = auth.uid() and p.platform_role = 'platform_admin' and p.status = 'active');
$$;

-- Tenant tables: members may READ their own company's rows. All writes go through backend.
do $$
declare t text;
begin
  foreach t in array array[
    'job_positions','candidates','resumes','candidate_profiles','interviews','interview_questions',
    'interview_answers','candidate_claims','claim_evidence','competency_scores','interview_reports',
    'token_usage','notifications'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('drop policy if exists %I on public.%I', t || '_select_member', t);
    execute format('create policy %I on public.%I for select to authenticated using (public.is_company_member(company_id))',
                   t || '_select_member', t);
  end loop;
end $$;

-- notifications: only the addressed user
drop policy if exists notifications_select_member on public.notifications;
drop policy if exists notifications_select_own on public.notifications;
create policy notifications_select_own on public.notifications for select to authenticated
  using (user_id = auth.uid() and public.is_company_member(company_id));

-- profiles: self read/update (cannot change platform_role/status)
alter table public.profiles enable row level security;
drop policy if exists profiles_select_self on public.profiles;
create policy profiles_select_self on public.profiles for select to authenticated using (id = auth.uid());
drop policy if exists profiles_update_self on public.profiles;
create policy profiles_update_self on public.profiles for update to authenticated
  using (id = auth.uid())
  with check (id = auth.uid()
    and platform_role = (select platform_role from public.profiles where id = auth.uid())
    and status = (select status from public.profiles where id = auth.uid()));

-- companies & members
alter table public.companies enable row level security;
drop policy if exists companies_select_member on public.companies;
create policy companies_select_member on public.companies for select to authenticated
  using (public.is_company_member(id));

alter table public.company_members enable row level security;
drop policy if exists members_select_same_company on public.company_members;
create policy members_select_same_company on public.company_members for select to authenticated
  using (public.is_company_member(company_id));

-- logs: members with owner/hr_manager role see own company's activity; admin uses backend aggregates
alter table public.activity_logs enable row level security;
drop policy if exists activity_select_owner_hr on public.activity_logs;
create policy activity_select_owner_hr on public.activity_logs for select to authenticated
  using (company_id is not null and public.has_company_role(company_id, array['owner','hr_manager']));

-- platform_settings: nobody via client (backend only)
alter table public.platform_settings enable row level security;
