from typing import Optional
from src.shared.models.types import User
from src.shared.services.supabase_client import get_supabase_client_with_error


class AuthService:
    """Supabase-backed authentication service."""

    def __init__(self) -> None:
        self._current_user: Optional[User] = None
        self._client, self._client_error = get_supabase_client_with_error()

    def get_current_user(self) -> Optional[User]:
        return self._current_user

    def sign_in(self, email: str, password: str) -> User:
        if not email or not password:
            raise ValueError("Email and password are required.")
        if self._client is None:
            raise ValueError(self._client_error or "Supabase is not configured.")
        res = self._client.auth.sign_in_with_password({"email": email, "password": password})
        if not res.user:
            raise ValueError("Invalid email or password.")
        meta = res.user.user_metadata or {}
        name = meta.get("name") or email.split("@")[0].replace(".", " ").title()
        initials = "".join(part[0] for part in name.split()[:2]).upper() or "U"
        self._current_user = User(id=res.user.id, name=name, email=email, role="Developer", avatar_initials=initials)
        return self._current_user

    def sign_up(self, name: str, email: str, password: str) -> User:
        if not name or not email or not password:
            raise ValueError("All fields are required.")
        if self._client is None:
            raise ValueError(self._client_error or "Supabase is not configured.")
        res = self._client.auth.sign_up({"email": email, "password": password, "options": {"data": {"name": name}}})
        if not res.user:
            raise ValueError("Could not create account.")
        initials = "".join(part[0] for part in name.split()[:2]).upper() or "U"
        self._current_user = User(id=res.user.id, name=name, email=email, role="Developer", avatar_initials=initials)
        return self._current_user

    def send_password_reset(self, email: str) -> str:
        if not email:
            raise ValueError("Please enter your email address.")
        if self._client is None:
            raise ValueError(self._client_error or "Supabase is not configured.")
        self._client.auth.reset_password_for_email(email)
        return f"Password reset email sent to {email}."

    def sign_out(self) -> None:
        if self._client is not None:
            try:
                self._client.auth.sign_out()
            except Exception:
                pass
        self._current_user = None
