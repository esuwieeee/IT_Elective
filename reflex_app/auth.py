"""Dual login (Admin / User) with cookie-backed session state."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from typing import Literal

import reflex as rx
from postgrest import APIError

from reflex_app.supabase_client import credentials_configured, get_supabase

Role = Literal["admin", "user"]

# Local demo accounts — used when Supabase is not configured.
# Replace with real users in Supabase `app_users` for production.
_DEMO_USERS: dict[str, dict[str, str]] = {
    "admin@example.com": {
        "password": "admin123",
        "role": "admin",
        "name": "Demo Admin",
    },
    "user@example.com": {
        "password": "user123",
        "role": "user",
        "name": "Demo User",
    },
}


def _hash_password(password: str) -> str:
    """Simple SHA-256 hash for demo DB rows (not a substitute for proper auth)."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def _verify_demo(email: str, password: str, role: str) -> dict[str, str] | None:
    record = _DEMO_USERS.get(email.lower().strip())
    if not record:
        return None
    if not hmac.compare_digest(record["password"], password):
        return None
    if record["role"] != role:
        return None
    return {"email": email.lower().strip(), "role": record["role"], "name": record["name"]}


class AuthState(rx.State):
    """Login form + cookie session for Admin / User."""

    email: str = ""
    password: str = ""
    selected_role: str = "user"
    error: str = ""
    loading: bool = False

    # Persisted in the browser so refresh keeps the session (server-readable).
    auth_email: str = rx.Cookie("", name="auth_email", path="/", max_age=60 * 60 * 24 * 7)
    auth_role: str = rx.Cookie("", name="auth_role", path="/", max_age=60 * 60 * 24 * 7)
    auth_name: str = rx.Cookie("", name="auth_name", path="/", max_age=60 * 60 * 24 * 7)
    auth_token: str = rx.Cookie("", name="auth_token", path="/", max_age=60 * 60 * 24 * 7)

    @rx.var
    def is_authenticated(self) -> bool:
        return bool(self.auth_token) and bool(self.auth_role)

    @rx.var
    def is_admin(self) -> bool:
        return self.auth_role == "admin"

    @rx.var
    def is_user(self) -> bool:
        return self.auth_role == "user"

    @rx.event
    def set_email(self, value: str):
        self.email = value
        self.error = ""

    @rx.event
    def set_password(self, value: str):
        self.password = value
        self.error = ""

    @rx.event
    def select_admin(self):
        self.selected_role = "admin"
        self.error = ""

    @rx.event
    def select_user(self):
        self.selected_role = "user"
        self.error = ""

    @rx.event
    async def login(self):
        self.loading = True
        self.error = ""
        email = self.email.strip()
        password = self.password
        role = self.selected_role

        if not email or not password:
            self.error = "Enter email and password."
            self.loading = False
            return

        if role not in ("admin", "user"):
            self.error = "Choose Admin or User."
            self.loading = False
            return

        account: dict[str, str] | None = None

        if credentials_configured():
            account = await self._login_supabase(email, password, role)
            if account is None and self.error:
                self.loading = False
                return
            # Fall back to demo accounts if the table is empty / unreachable
            # and no explicit DB error was set for wrong credentials.
            if account is None:
                account = _verify_demo(email, password, role)
                if account is None:
                    self.error = (
                        self.error
                        or "Invalid credentials, or role does not match this account."
                    )
                    self.loading = False
                    return
        else:
            account = _verify_demo(email, password, role)
            if account is None:
                # Wrong role vs wrong password — give a clear dual-login message
                demo = _DEMO_USERS.get(email.lower())
                if demo and hmac.compare_digest(demo["password"], password) and demo["role"] != role:
                    self.error = (
                        f"This account is a {demo['role'].title()}. "
                        f"Switch the login type to {demo['role'].title()}."
                    )
                else:
                    self.error = "Invalid email or password."
                self.loading = False
                return

        self.auth_email = account["email"]
        self.auth_role = account["role"]
        self.auth_name = account["name"]
        self.auth_token = secrets.token_urlsafe(24)
        self.password = ""
        self.loading = False

        if account["role"] == "admin":
            return rx.redirect("/admin")
        return rx.redirect("/user")

    async def _login_supabase(
        self, email: str, password: str, role: str
    ) -> dict[str, str] | None:
        """Authenticate against public.app_users when Supabase is configured."""
        try:
            supabase = await get_supabase()
            response = await (
                supabase.table("app_users")
                .select("email,role,display_name,password_hash")
                .eq("email", email.lower())
                .limit(1)
                .execute()
            )
        except APIError as error:
            self.error = f"Login failed: {error.message}"
            return None
        except Exception as error:  # noqa: BLE001
            # Table may not exist yet — fall through to demo accounts.
            if os.environ.get("AUTH_DEBUG"):
                self.error = f"Supabase auth error: {error}"
            return None

        rows = response.data or []
        if not rows:
            return None

        row = rows[0]
        expected = row.get("password_hash") or ""
        if not hmac.compare_digest(expected, _hash_password(password)):
            self.error = "Invalid email or password."
            return None
        if row.get("role") != role:
            self.error = (
                f"This account is a {str(row.get('role')).title()}. "
                f"Switch the login type to {str(row.get('role')).title()}."
            )
            return None

        return {
            "email": row["email"],
            "role": row["role"],
            "name": row.get("display_name") or row["email"],
        }

    @rx.event
    def logout(self):
        self.auth_email = ""
        self.auth_role = ""
        self.auth_name = ""
        self.auth_token = ""
        self.email = ""
        self.password = ""
        self.error = ""
        return rx.redirect("/login")

    @rx.event
    def require_login(self):
        if not self.is_authenticated:
            return rx.redirect("/login")

    @rx.event
    def require_admin(self):
        if not self.is_authenticated:
            return rx.redirect("/login")
        if self.auth_role != "admin":
            return rx.redirect("/user")

    @rx.event
    def require_user(self):
        if not self.is_authenticated:
            return rx.redirect("/login")
        if self.auth_role != "user":
            return rx.redirect("/admin")

    def _home_for_role(self):
        if self.auth_role == "admin":
            return rx.redirect("/admin")
        if self.auth_role == "user":
            return rx.redirect("/user")
        return rx.redirect("/login")

    @rx.event
    def redirect_if_logged_in(self):
        """On /login: skip the form when a session cookie already exists."""
        if self.is_authenticated:
            return self._home_for_role()

    @rx.event
    def redirect_from_index(self):
        """On /: send visitors to role home or the login page."""
        if self.is_authenticated:
            return self._home_for_role()
        return rx.redirect("/login")
