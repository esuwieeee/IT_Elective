-- Optional: dual-login accounts in Supabase.
-- Run after supabase/setup.sql. Demo password hashes are SHA-256 of the plain passwords
-- (admin123 / user123). Prefer Supabase Auth for production.

create table if not exists app_users (
  id bigint primary key generated always as identity,
  email text not null unique,
  password_hash text not null,
  role text not null check (role in ('admin', 'user')),
  display_name text not null
);

alter table app_users enable row level security;

-- Publishable/anon key can look up a single user by email for this demo login.
-- Tighten this (or switch to Supabase Auth) before production.
grant select on public.app_users to anon;

drop policy if exists "anon can read app_users for login" on public.app_users;
create policy "anon can read app_users for login"
on public.app_users
for select to anon
using (true);

-- Seed demo accounts if empty
-- password_hash = sha256("admin123") / sha256("user123")
insert into app_users (email, password_hash, role, display_name)
select *
from (values
  (
    'admin@example.com',
    '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9',
    'admin',
    'Demo Admin'
  ),
  (
    'user@example.com',
    'e606e38b0d8c19b24cf0ee3808183162ea7cd63ff7912dbb22b5e803286b4446',
    'user',
    'Demo User'
  )
) as seed(email, password_hash, role, display_name)
where not exists (select 1 from app_users limit 1);
