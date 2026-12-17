import tkinter as tk
from src.shared.theme.theme_manager import ThemeManager


class Badge(tk.Label):
    """Status pill badge supporting Critical, Warning, Healthy, and Neutral variants."""

    def __init__(self, parent: tk.Widget, theme: ThemeManager, text: str, variant: str = "neutral") -> None:
        self.theme = theme
        self.variant = variant
        super().__init__(parent, text=text, padx=10, pady=3, font=theme.font(8, "bold"))
        self.refresh_theme()
        self.theme.subscribe(self.refresh_theme)

    def refresh_theme(self) -> None:
        if not self.winfo_exists():
            return
        c = self.theme.colors
        mapping = {
            "critical": (c["error_container"], c["on_error_container"]),
            "high": (c["error_container"], c["on_error_container"]),
            "warning": (c["warning_container"], c["on_warning_container"]),
            "medium": (c["warning_container"], c["on_warning_container"]),
            "healthy": (c["success_container"], c["on_success_container"]),
            "low": (c["surface_container_highest"], c["on_surface_variant"]),
            "primary": (c["primary_container"], c["on_primary_container"]),
            "secondary": (c["secondary_container"], c["on_secondary_container"]),
            "neutral": (c["surface_container_highest"], c["on_surface_variant"]),
        }
        bg, fg = mapping.get(self.variant.lower(), mapping["neutral"])
        self.configure(bg=bg, fg=fg, font=self.theme.font(8, "bold"))
