-- Persist Chamber Bag carts per storefront username.
-- Run in Supabase SQL Editor (optional). Until this exists, carts use data/carts.json.

create table if not exists carts (
  username text primary key,
  lines jsonb not null default '[]'::jsonb,
  updated_at bigint not null
);

alter table carts enable row level security;

grant select, insert, update, delete on public.carts to anon;

drop policy if exists "anon carts access" on public.carts;
create policy "anon carts access"
on public.carts
for all
to anon
using (true)
with check (true);

-- Note: tighten these policies before production.
