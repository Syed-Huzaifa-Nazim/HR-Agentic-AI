-- demo.sql: Synthetic demo seed notes & platform admin bootstrap template
-- To promote the first platform admin after signing up via Supabase Auth:
-- update public.profiles set platform_role = 'platform_admin' where id = '<your-auth-user-uuid>';

-- Synthetic demo settings check
insert into public.platform_settings(key, value) values
  ('ai_enabled', 'true'::jsonb),
  ('global_daily_token_cap', '400000'::jsonb),
  ('default_interview_token_budget', '60000'::jsonb),
  ('registration_open', 'true'::jsonb)
on conflict (key) do nothing;
