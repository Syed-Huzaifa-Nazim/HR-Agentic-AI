-- verify_isolation.sql: Manual SQL smoke check for RLS policies on Supabase
-- Run inside Supabase SQL Editor to verify anon is revoked and member scoping works.

-- 1. Verify RLS is enabled on all public tables
select tablename, rowsecurity
from pg_tables
where schemaname = 'public'
order by tablename;

-- 2. Verify anon has no privileges on public tables
select table_name, privilege_type
from information_schema.role_table_grants
where grantee = 'anon' and table_schema = 'public';
