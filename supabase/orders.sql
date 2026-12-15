-- Persist checkout orders / purchase history.
-- Run in Supabase SQL Editor once. Until this exists, orders use data/orders.json.

create table if not exists orders (
  id text primary key,
  user_email text not null,
  lines jsonb not null default '[]'::jsonb,
  total double precision not null default 0,
  created_at bigint not null
);

create index if not exists orders_user_email_idx on public.orders (lower(user_email));
create index if not exists orders_created_at_idx on public.orders (created_at desc);

alter table orders enable row level security;

grant select, insert, update, delete on public.orders to anon;

drop policy if exists "anon orders access" on public.orders;
create policy "anon orders access"
on public.orders
for all
to anon
using (true)
with check (true);

-- Note: tighten these policies before production (service role / auth).
