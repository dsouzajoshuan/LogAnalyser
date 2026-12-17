from typing import Callable, Optional
from src.shared.models.types import User
from src.shared.services.auth_service import AuthService
from src.shared.utils.validators import validate_email


class LoginState:
    """State & handlers for sign in, sign up, and forgot password."""

    def __init__(self, auth_service: AuthService, on_authenticated: Callable[[User], None]) -> None:
        self.auth_service = auth_service
        self.on_authenticated = on_authenticated
        self.mode = "signin"  # "signin", "signup", "forgot"

    def submit_signin(self, email: str, password: str) -> Optional[str]:
        if not validate_email(email):
            return "Please enter a valid email address."
        try:
            user = self.auth_service.sign_in(email, password)
            self.on_authenticated(user)
            return None
        except ValueError as exc:
            return str(exc)

    def submit_signup(self, name: str, email: str, password: str) -> Optional[str]:
        if not name.strip():
            return "Full name is required."
        if not validate_email(email):
            return "Please enter a valid email address."
        try:
            user = self.auth_service.sign_up(name, email, password)
            self.on_authenticated(user)
            return None
        except ValueError as exc:
            return str(exc)

    def submit_forgot(self, email: str) -> tuple[bool, str]:
        if not validate_email(email):
            return False, "Please enter a valid email address."
        try:
            msg = self.auth_service.send_password_reset(email)
            return True, msg
        except ValueError as exc:
            return False, str(exc)
