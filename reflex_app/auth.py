"""Username/password login with HMAC-signed session cookies."""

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
        ("ADMIN_USERNAME", "ADMIN_EMAIL", "ADMIN_PASSWORD", "ADMIN_NAME", "admin"),
        ("USER_USERNAME", "USER_EMAIL", "USER_PASSWORD", "USER_NAME", "user"),
    )
    for username_key, email_fallback_key, password_key, name_key, role in pairs:
        username = os.environ.get(username_key, "").strip()
        if not username:
            # Back-compat: treat legacy EMAIL env as the login username.
            username = os.environ.get(email_fallback_key, "").strip()
        password = os.environ.get(password_key, "")
        if not username or not password:
            continue
        name = os.environ.get(name_key, "").strip() or role.title()
        accounts.append(
            {
                "username": username.lower(),
                "password": password,
                "role": role,
                "name": name,
            }
        )
    return accounts


def _issue_session(username: str, role: str, name: str) -> str:
    secret = _auth_secret()
    if not secret:
        raise RuntimeError("AUTH_SECRET is not configured")
    exp = int(time.time()) + _SESSION_MAX_AGE
    nonce = secrets.token_hex(8)
    safe_name = name.replace("|", " ").strip() or role.title()
    safe_user = username.replace("|", "").strip().lower()
    payload = f"{safe_user}|{role}|{safe_name}|{exp}|{nonce}"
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
    username, role, name, exp_s, nonce, sig = parts
    payload = f"{username}|{role}|{name}|{exp_s}|{nonce}"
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
    if not username:
        return None
    return {"username": username, "role": role, "name": name}


def _authenticate(username: str, password: str) -> dict[str, str] | None:
    """Match username/password against env-configured accounts; role comes from the account."""
    username_l = username.lower().strip()
    for account in _env_accounts():
        if account["username"] != username_l:
            continue
        left = hashlib.sha256(account["password"].encode("utf-8")).digest()
        right = hashlib.sha256(password.encode("utf-8")).digest()
        if not hmac.compare_digest(left, right):
            return None
        return {
            "username": account["username"],
            "role": account["role"],
            "name": account["name"],
        }
    return None


class AuthState(rx.State):
    """Login form + HMAC-signed cookie session (selected role must match account)."""

    username: str = ""
    password: str = ""
    login_role: str = "user"  # "admin" | "user" — dual login toggle
    error: str = ""
    loading: bool = False

    # Single signed cookie — role/username inside the payload are not trusted alone.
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
    def auth_username(self) -> str:
        data = _verify_session(self.auth_session)
        return data["username"] if data else ""

    @rx.var
    def is_admin(self) -> bool:
        data = _verify_session(self.auth_session)
        return bool(data and data["role"] == "admin")

    @rx.var
    def is_user(self) -> bool:
        data = _verify_session(self.auth_session)
        return bool(data and data["role"] == "user")

    @rx.event
    def set_username(self, value: str):
        self.username = value
        self.error = ""

    @rx.event
    def set_password(self, value: str):
        self.password = value
        self.error = ""

    @rx.event
    def set_login_role(self, role: str):
        if role in ("admin", "user"):
            self.login_role = role
            self.error = ""

    @rx.event
    def clear_error(self):
        self.error = ""

    @rx.event
    def login(self, form_data: dict[str, Any] | None = None):
        """Sign in from the button or from Enter inside the login form."""
        self.loading = True
        self.error = ""
        data = form_data or {}
        # Prefer submitted form values so login works even if on_change lagged.
        username = str(data.get("username") or self.username or "").strip()
        password = str(data.get("password") or self.password or "")
        if username:
            self.username = username
        selected_role = self.login_role if self.login_role in ("admin", "user") else "user"

        if not username or not password:
            self.error = "Enter username and password."
            self.loading = False
            return

        if not _auth_secret():
            self.error = "Server auth is not configured (missing AUTH_SECRET)."
            self.loading = False
            return

        if not _env_accounts():
            self.error = (
                "No login accounts configured. Set ADMIN_USERNAME/ADMIN_PASSWORD "
                "and USER_USERNAME/USER_PASSWORD in the environment."
            )
            self.loading = False
            return

        account = _authenticate(username, password)
        if not account:
            self.error = "Invalid username or password."
            self.loading = False
            return

        if account["role"] != selected_role:
            role_label = "Admin" if selected_role == "admin" else "User"
            article = "an" if selected_role == "admin" else "a"
            self.error = (
                f"This account is not {article} {role_label} login. "
                "Switch the Admin/User toggle to match the account."
            )
            self.loading = False
            return

        try:
            self.auth_session = _issue_session(
                account["username"], account["role"], account["name"]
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
        self.username = ""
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
        """Block /admin unless a valid Admin session exists — never auto-open User desk."""
        data = self.verified_session()
        if not data or data["role"] != "admin":
            # Clear any mismatched session so the URL cannot skip login.
            self.auth_session = ""
            self.error = "Sign in with an Admin account to open the atelier desk."
            return rx.redirect("/login")

    @rx.event
    def require_user(self):
        """Block /user unless a valid User session exists — never auto-open Admin desk."""
        data = self.verified_session()
        if not data or data["role"] != "user":
            self.auth_session = ""
            self.error = "Sign in with a User account to open the storefront."
            return rx.redirect("/login")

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
