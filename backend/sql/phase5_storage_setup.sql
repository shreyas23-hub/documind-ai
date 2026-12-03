-- Run in the Supabase SQL Editor after reviewing your project configuration.
-- Creates a private bucket. There is deliberately no public read policy.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'private-legal-documents',
  'private-legal-documents',
  false,
  10485760,
  array['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document']
)
on conflict (id) do update set
  public = false,
  file_size_limit = 10485760,
  allowed_mime_types = excluded.allowed_mime_types;

-- Users can only read objects whose first folder is their own Auth UUID.
create policy "document owners can read own objects"
on storage.objects for select to authenticated
using (
  bucket_id = 'private-legal-documents'
  and (storage.foldername(name))[1] = auth.uid()::text
);

create policy "document owners can upload own objects"
on storage.objects for insert to authenticated
with check (
  bucket_id = 'private-legal-documents'
  and (storage.foldername(name))[1] = auth.uid()::text
);

create policy "document owners can delete own objects"
on storage.objects for delete to authenticated
using (
  bucket_id = 'private-legal-documents'
  and (storage.foldername(name))[1] = auth.uid()::text
);

-- No UPDATE policy: uploaded objects cannot be overwritten through this policy set.
