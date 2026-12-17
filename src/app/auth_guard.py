from src.shared.services.auth_service import AuthService


class AuthGuard:
    """Checks whether a user session is active before allowing access to authenticated routes."""

    def __init__(self, auth_service: AuthService) -> None:
        self.auth_service = auth_service

    def is_authenticated(self) -> bool:
        return self.auth_service.get_current_user() is not None
