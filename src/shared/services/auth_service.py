from typing import Optional
from src.shared.models.types import User


class AuthService:
    """Mock authentication service (ready to swap for Supabase later)."""

    def __init__(self) -> None:
        self._current_user: Optional[User] = None

    def get_current_user(self) -> Optional[User]:
        return self._current_user

    def sign_in(self, email: str, password: str) -> User:
        if not email or not password:
            raise ValueError("Email and password are required.")
        if len(password) < 4:
            raise ValueError("Invalid credentials. Password must be at least 4 characters.")
        name = email.split("@")[0].replace(".", " ").title()
        initials = "".join(part[0] for part in name.split()[:2]).upper() or "U"
        self._current_user = User(id="usr_001", name=name, email=email, role="Developer", avatar_initials=initials)
        return self._current_user

    def sign_up(self, name: str, email: str, password: str) -> User:
        if not name or not email or not password:
            raise ValueError("All fields are required.")
        initials = "".join(part[0] for part in name.split()[:2]).upper() or "U"
        self._current_user = User(id="usr_001", name=name, email=email, role="Developer", avatar_initials=initials)
        return self._current_user

    def send_password_reset(self, email: str) -> str:
        if not email:
            raise ValueError("Please enter your email address.")
        return f"Password reset instructions sent to {email} (mock)."

    def sign_out(self) -> None:
        self._current_user = None
