from src.shared.models.types import UserPreferences


class ProfileService:
    """Mock profile & preferences service."""

    def __init__(self) -> None:
        self._prefs = UserPreferences()

    def get_preferences(self) -> UserPreferences:
        return self._prefs

    def update_preferences(self, prefs: UserPreferences) -> UserPreferences:
        self._prefs = prefs
        return self._prefs
