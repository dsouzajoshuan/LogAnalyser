from typing import Optional
from src.shared.models.types import User, UserPreferences
from src.shared.services.auth_service import AuthService
from src.shared.services.profile_service import ProfileService


class ProfileState:
    """State for account details, preferences, and monthly activity."""

    def __init__(self, auth_service: AuthService, profile_service: ProfileService) -> None:
        self.auth_service = auth_service
        self.profile_service = profile_service

    def get_user(self) -> Optional[User]:
        return self.auth_service.get_current_user()

    def get_preferences(self) -> UserPreferences:
        return self.profile_service.get_preferences()

    def save_preferences(self, prefs: UserPreferences) -> UserPreferences:
        return self.profile_service.update_preferences(prefs)
