# Reflex + Supabase (local)

A pure-Python [Reflex](https://reflex.dev) web app with **Admin / User dual login** (cookie session) and an `instruments` list from [Supabase](https://supabase.com).

### Demo logins (no Supabase users required)

| Role | Email | Password |
| --- | --- | --- |
| Admin | `admin@example.com` | `admin123` |
| User | `user@example.com` | `user123` |

Pick the matching **Admin** or **User** toggle on `/login`. Session cookies last 7 days. Optional DB users: run [`supabase/app_users.sql`](supabase/app_users.sql).

## Prerequisites

- Python **3.12+**
- [uv](https://docs.astral.sh/uv/) (recommended) or pip + venv
- A free [Supabase](https://supabase.com/dashboard) account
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

Or with pip:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Step 5 — Configure local environment

```bash
cp .env.example .env
```

Edit `.env` and paste your real URL and key. `.env` is gitignored.

Without credentials the UI still runs using **demo rows** so you can verify Reflex first.

## Step 6 — Run locally

```bash
uv run reflex run
```

- App URL: [http://localhost:3847](http://localhost:3847)

  In `dev` mode Reflex may also open a separate backend port; for a single port use  
  `uv run reflex run --env prod --backend-port 3847 --frontend-port 3847`.

Open the URL. You should see the three instruments (demo data until `.env` is set, then Supabase). Use **Refresh** to reload.

Useful flags:

```bash
# more logs while debugging
uv run reflex run --loglevel debug

# compile-only smoke check (no server)
uv run reflex compile --dry
```

## Project layout

| Path | Role |
| --- | --- |
| `reflex_app/reflex_app.py` | UI + State + async Supabase client |
| `rxconfig.py` | App name and local ports |
| `supabase/setup.sql` | One-shot schema + seed + RLS |
| `.env.example` | Credential template |

## How the code talks to Supabase

1. `load_dotenv()` reads `.env`.
2. `acreate_client(...)` builds one async client (Reflex handlers are async).
3. `State.load_instruments` runs `on_load` and on **Refresh**:
   `supabase.table("instruments").select("*").execute()`.
4. Results land in `State.instruments`; Reflex re-renders the list.

## Next steps (optional)

- Add insert/update/delete UI and matching RLS policies.
- Wire [Supabase Auth](https://supabase.com/docs/guides/auth) for signed-in users.
- Deploy with env vars set on the host (never commit `.env`).

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| Amber “Demo data” banner | `.env` missing or placeholders not replaced; restart after editing |
| Red error / empty list | Re-run `supabase/setup.sql`; check URL/key; ensure Data API exposes `public.instruments` |
| Port in use | Change `frontend_port` / `backend_port` in `rxconfig.py` |
| First run is slow | Reflex downloads frontend deps once into `.web/` |
