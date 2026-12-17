from typing import Callable, Optional
import customtkinter as ctk
from src.shared.theme.theme_manager import ThemeManager


class AppButton(ctk.CTkButton):
    """Modern rounded button with primary, secondary, ghost, and danger variants."""

    def __init__(
        self,
        parent,
        theme: ThemeManager,
        text: str,
        command: Optional[Callable[[], None]] = None,
        variant: str = "primary",
        padx: int = 16,
        pady: int = 8,
    ) -> None:
        self.theme = theme
        self.variant = variant
        c = theme.colors
        fg_color, text_color, hover_color = self._colors_for(c, variant)
        super().__init__(
            parent,
            text=text,
            command=command,
            fg_color=fg_color,
            text_color=text_color,
            hover_color=hover_color,
            corner_radius=8,
            height=max(32, pady * 2 + 16),
            font=theme.font(10, "bold" if variant == "primary" else "normal"),
        )
        self.theme.subscribe(self.refresh_theme)

    def _colors_for(self, c: dict, variant: str) -> tuple[str, str, str]:
        mapping = {
            "primary": (c["primary_container"], c["on_primary_container"], c["primary"]),
            "secondary": (c["surface_container_high"], c["on_surface"], c["surface_container_highest"]),
            "ghost": ("transparent", c["on_surface_variant"], c["surface_container_high"]),
            "danger": (c["error_container"], c["on_error_container"], c["error"]),
        }
        return mapping.get(variant, mapping["primary"])

    def refresh_theme(self) -> None:
        if not self.winfo_exists():
            return
        fg_color, text_color, hover_color = self._colors_for(self.theme.colors, self.variant)
        self.configure(fg_color=fg_color, text_color=text_color, hover_color=hover_color)
