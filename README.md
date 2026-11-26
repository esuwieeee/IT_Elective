# Opus & Pearl — Reflex musical instrument store

A pure-Python [Reflex](https://reflex.dev) atelier storefront (Opus & Pearl UI) with:

- **Admin / User dual login** (HMAC-signed sessions)
- **Admin inventory CRUD** (create, edit, archive, stock tags)
- **User Chamber Collection storefront, Chamber Bag cart, and checkout** (stock validation + order confirmation)
- **Admin live sync** — checkout deducts stock immediately; Admin dashboard polls stock + order log every 3s
- **Catalog** — 140 PHP-priced musical instruments across 7 departments (`reflex_app/catalog_seed.json`)
- **UI** — Playfair Display + Manrope, gold atelier palette — Reflex Python only (no HTML/JS UI code)

Architecture: UI in `reflex_app/components/`, business logic in `*_state.py` / `*_store.py`.

Inventory defaults to `data/inventory.json` (auto-seeded from the catalog). Orders go to `data/orders.json`. Optional Supabase: [`supabase/inventory.sql`](supabase/inventory.sql).

## Prerequisites

- Python **3.12+**
- [uv](https://docs.astral.sh/uv/) (recommended) or pip + venv
- A free [Supabase](https://supabase.com/dashboard) account (for live instruments data)
- Node.js is pulled in automatically by Reflex for the frontend toolchain

---

## Step 1 — Create a Supabase project

1. Open [https://supabase.com/dashboard](https://supabase.com/dashboard) and sign in.
2. **New project** → pick an org, name, database password, and region.
3. Wait until the project status is healthy.

## Step 2 — Create the sample table

1. In the project, open **SQL** → **New query**.
2. Paste and run the script in [`supabase/setup.sql`](supabase/setup.sql).
3. Confirm rows under **Table Editor** → `instruments` (`violin`, `viola`, `cello`).

That script enables **Row Level Security** and a policy so the `anon` / publishable key can `SELECT`.

## Step 3 — Copy API credentials

1. Dashboard → **Connect** (or **Project Settings** → **API Keys**).
2. Copy:
   - **Project URL** → `SUPABASE_URL`
   - **Publishable** key (or legacy **anon** key) → `SUPABASE_PUBLISHABLE_KEY`

Do **not** commit the secret / `service_role` key into this app.

## Step 4 — Clone / open this repo and install deps

```bash
cd <this-repo>
uv sync
```

## Step 5 — Configure local environment

```bash
cp .env.example .env
```

Edit `.env` and set:

- Supabase URL/key (optional until you want live instruments)
- `AUTH_SECRET` — long random string used to sign sessions
- `ADMIN_USERNAME` / `ADMIN_PASSWORD` — Admin account
- `USER_USERNAME` / `USER_PASSWORD` — User (storefront) account

`.env` is gitignored. Passwords are never stored in the repo.

## Step 6 — Run locally

```bash
uv run reflex run
```

- App URL: [http://localhost:3847](http://localhost:3847)

Open `/login` and sign in with **username** and **password** from `.env`. Role is inferred from the account.

Useful flags:

```bash
uv run reflex run --loglevel debug
uv run reflex compile --dry
```

## Auth model

- Dual login: Admin vs User toggle must match the account role.
- Credentials are read from environment variables only.
- After login, the browser stores one `auth_session` cookie. The server verifies an HMAC signature and expiry on every protected page — forging `auth_role` in the browser does not work.
- Sessions last 7 days (or until logout).

## Project layout

| Path | Role |
| --- | --- |
| `reflex_app/reflex_app.py` | UI pages |
| `reflex_app/auth.py` | Dual login + signed sessions |
| `reflex_app/supabase_client.py` | Async Supabase client |
| `rxconfig.py` | App name and local ports |
| `supabase/setup.sql` | Instruments schema + seed + RLS |
| `.env.example` | Env template (no secrets) |

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| “Server auth is not configured” | Set `AUTH_SECRET` in `.env` and restart |
| “No login accounts configured” | Set Admin/User username and password env vars |
| Amber “Demo data” on instruments | Supabase URL/key missing; instruments still use sample rows |
| Port in use | Change ports in `rxconfig.py` or stop the other process |
