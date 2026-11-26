"""Dual login (Admin / User) with HMAC-signed session cookies."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import time
from typing import Any

import reflex as rx
from dotenv import load_dotenv

load_dotenv()

_SESSION_MAX_AGE = 60 * 60 * 24 * 7  # 7 days


def _auth_secret() -> bytes:
    return os.environ.get("AUTH_SECRET", "").strip().encode("utf-8")


def _env_accounts() -> list[dict[str, str]]:
    """Accounts come only from environment variables — never hardcoded."""
    accounts: list[dict[str, str]] = []
    pairs = (
        ("ADMIN_EMAIL", "ADMIN_PASSWORD", "ADMIN_NAME", "admin"),
        ("USER_EMAIL", "USER_PASSWORD", "USER_NAME", "user"),
    )
    for email_key, password_key, name_key, role in pairs:
        email = os.environ.get(email_key, "").strip().lower()
        password = os.environ.get(password_key, "")
        if not email or not password:
            continue
        name = os.environ.get(name_key, "").strip() or role.title()
        accounts.append(
            {"email": email, "password": password, "role": role, "name": name}
        )
    return accounts


def _issue_session(email: str, role: str, name: str) -> str:
    secret = _auth_secret()
    if not secret:
        raise RuntimeError("AUTH_SECRET is not configured")
    exp = int(time.time()) + _SESSION_MAX_AGE
    nonce = secrets.token_hex(8)
    # Encode display name without pipe characters
    safe_name = name.replace("|", " ").strip() or role.title()
    payload = f"{email}|{role}|{safe_name}|{exp}|{nonce}"
    sig = hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}|{sig}"


def _verify_session(token: str) -> dict[str, str] | None:
    """Validate the signed session cookie. Forged role cookies cannot pass."""
    secret = _auth_secret()
    if not token or not secret:
        return None
    parts = token.split("|")
    if len(parts) != 6:
        return None
    email, role, name, exp_s, nonce, sig = parts
    payload = f"{email}|{role}|{name}|{exp_s}|{nonce}"
    expected = hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, sig):
        return None
    try:
        exp = int(exp_s)
    except ValueError:
        return None
    if exp < int(time.time()):
        return None
    if role not in ("admin", "user"):
        return None
    if not email:
        return None
    return {"email": email, "role": role, "name": name}


def _authenticate(email: str, password: str, role: str) -> dict[str, str] | None:
    """Match email/password/role against env-configured accounts only."""
    email_l = email.lower().strip()
    for account in _env_accounts():
        if account["email"] != email_l:
            continue
        # Hash first so compare_digest always gets equal-length digests
        left = hashlib.sha256(account["password"].encode("utf-8")).digest()
        right = hashlib.sha256(password.encode("utf-8")).digest()
        if not hmac.compare_digest(left, right):
            return None
        if account["role"] != role:
            # Password ok but wrong Admin/User toggle
            return {"__wrong_role__": account["role"]}
        return {
            "email": account["email"],
            "role": account["role"],
            "name": account["name"],
        }
    return None


class AuthState(rx.State):
    """Login form + HMAC-signed cookie session for Admin / User."""

    email: str = ""
    password: str = ""
    selected_role: str = "user"
    error: str = ""
    loading: bool = False

    # Single signed cookie — role/email inside the payload are not trusted alone.
    auth_session: str = rx.Cookie(
        "",
        name="auth_session",
        path="/",
        max_age=_SESSION_MAX_AGE,
    )

    @rx.var
    def is_authenticated(self) -> bool:
        return bool(_verify_session(self.auth_session))

    @rx.var
    def auth_role(self) -> str:
        data = _verify_session(self.auth_session)
        return data["role"] if data else ""

    @rx.var
    def auth_name(self) -> str:
        data = _verify_session(self.auth_session)
        return data["name"] if data else ""

    @rx.var
    def auth_email(self) -> str:
        data = _verify_session(self.auth_session)
        return data["email"] if data else ""

    @rx.var
    def is_admin(self) -> bool:
        data = _verify_session(self.auth_session)
        return bool(data and data["role"] == "admin")

    @rx.var
    def is_user(self) -> bool:
        data = _verify_session(self.auth_session)
        return bool(data and data["role"] == "user")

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
    def login(self):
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

        if not _auth_secret():
            self.error = "Server auth is not configured (missing AUTH_SECRET)."
            self.loading = False
            return

        if not _env_accounts():
            self.error = (
                "No login accounts configured. Set ADMIN_EMAIL/ADMIN_PASSWORD "
                "and USER_EMAIL/USER_PASSWORD in the environment."
            )
            self.loading = False
            return

        account = _authenticate(email, password, role)
        if account and account.get("__wrong_role__"):
            real_role = str(account["__wrong_role__"]).title()
            self.error = (
                f"This account is a {real_role}. "
                f"Switch the login type to {real_role}."
            )
            self.loading = False
            return

        if not account:
            self.error = "Invalid email or password."
            self.loading = False
            return

        try:
            self.auth_session = _issue_session(
                account["email"], account["role"], account["name"]
            )
        except RuntimeError as error:
            self.error = str(error)
            self.loading = False
            return

        self.password = ""
        self.loading = False

        if account["role"] == "admin":
            return rx.redirect("/admin")
        return rx.redirect("/user")

    @rx.event
    def logout(self):
        self.auth_session = ""
        self.email = ""
        self.password = ""
        self.error = ""
        return rx.redirect("/login")

    def verified_session(self) -> dict[str, str] | None:
        """Server-side verified session payload, or None if missing/invalid."""
        return _verify_session(self.auth_session)

    @rx.event
    def require_login(self):
        if not self.verified_session():
            return rx.redirect("/login")

    @rx.event
    def require_admin(self):
        data = self.verified_session()
        if not data:
            return rx.redirect("/login")
        if data["role"] != "admin":
            return rx.redirect("/user")

    @rx.event
    def require_user(self):
        data = self.verified_session()
        if not data:
            return rx.redirect("/login")
        if data["role"] != "user":
            return rx.redirect("/admin")

    def _home_for_role(self) -> Any:
        data = self.verified_session()
        if not data:
            return rx.redirect("/login")
        if data["role"] == "admin":
            return rx.redirect("/admin")
        if data["role"] == "user":
            return rx.redirect("/user")
        return rx.redirect("/login")

    @rx.event
    def redirect_if_logged_in(self):
        if self.verified_session():
            return self._home_for_role()

    @rx.event
    def redirect_from_index(self):
        if self.verified_session():
            return self._home_for_role()
        return rx.redirect("/login")
