-- Run this once in the Supabase SQL Editor (Dashboard → SQL → New query).
-- Creates the instruments table used by this Reflex app.

create table if not exists instruments (
  id bigint primary key generated always as identity,
  name text not null
);

-- Seed sample rows only when the table is empty
insert into instruments (name)
select *
from (values
  ('violin'),
  ('viola'),
  ('cello')
) as seed(name)
where not exists (select 1 from instruments limit 1);

grant select on public.instruments to anon;

alter table instruments enable row level security;

drop policy if exists "public can read instruments" on public.instruments;

create policy "public can read instruments"
on public.instruments
for select to anon
using (true);
