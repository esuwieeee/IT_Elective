-- Inventory table for Admin CRUD + User storefront.
-- Run in Supabase SQL Editor after creating your project.
-- Until this exists, the app stores inventory in local data/inventory.json.

create table if not exists inventory (
  id text primary key,
  name text not null,
  category text not null,
  price double precision not null check (price >= 0),
  stock_quantity integer not null check (stock_quantity >= 0),
  stock_tag text not null default 'auto'
    check (stock_tag in ('auto', 'low_stock', 'out_of_stock', 'normal')),
  archived boolean not null default false,
  created_at bigint not null,
  updated_at bigint not null
);

alter table inventory enable row level security;

grant select, insert, update, delete on public.inventory to anon;

drop policy if exists "anon inventory access" on public.inventory;
create policy "anon inventory access"
on public.inventory
for all
to anon
using (true)
with check (true);

-- Note: tighten these policies (or use authenticated roles) before production.
