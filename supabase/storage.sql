-- Public bucket for Admin-uploaded product photos.
-- Run once in Supabase SQL Editor (Dashboard → Storage also works via UI).

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'product-images',
  'product-images',
  true,
  5242880, -- 5 MB
  array['image/jpeg', 'image/png', 'image/webp', 'image/gif']
)
on conflict (id) do update
set
  public = excluded.public,
  file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;

-- Allow anonymous read (storefront image tags)
drop policy if exists "anon read product images" on storage.objects;
create policy "anon read product images"
on storage.objects
for select
to anon
using (bucket_id = 'product-images');

-- Allow anonymous upload/update from the Reflex Admin desk
drop policy if exists "anon upload product images" on storage.objects;
create policy "anon upload product images"
on storage.objects
for insert
to anon
with check (bucket_id = 'product-images');

drop policy if exists "anon update product images" on storage.objects;
create policy "anon update product images"
on storage.objects
for update
to anon
using (bucket_id = 'product-images')
with check (bucket_id = 'product-images');

-- Note: tighten these policies before production (auth-only Admin uploads).
