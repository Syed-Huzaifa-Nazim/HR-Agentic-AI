-- 005_storage.sql: Private resumes storage bucket and RLS

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'resumes',
  'resumes',
  false,
  5242880,
  array[
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
  ]
)
on conflict (id) do nothing;

drop policy if exists resumes_read_own_company on storage.objects;
create policy resumes_read_own_company on storage.objects for select to authenticated
using (
  bucket_id = 'resumes'
  and public.is_company_member(((storage.foldername(name))[1])::uuid)
);
