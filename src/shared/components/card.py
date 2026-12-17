import customtkinter as ctk
from src.shared.theme.theme_manager import ThemeManager


class Card(ctk.CTkFrame):
    """Modern rounded surface container card."""

    def __init__(self, parent, theme: ThemeManager, padding: int = 16, elevated: bool = False, width: int = 0) -> None:
        c = theme.colors
        bg = c["surface_container_high"] if elevated else c["surface_container"]
        kwargs = {"fg_color": bg, "border_color": c["outline_variant"], "border_width": 1, "corner_radius": 12}
        if width > 0:
            kwargs["width"] = width
        super().__init__(parent, **kwargs)
        self.theme = theme
        self.elevated = elevated
        self.configure(padx=padding, pady=padding) if hasattr(self, "padx") else None
        self.theme.subscribe(self.refresh_theme)

    def refresh_theme(self) -> None:
        if not self.winfo_exists():
            return
        c = self.theme.colors
        bg = c["surface_container_high"] if self.elevated else c["surface_container"]
        self.configure(fg_color=bg, border_color=c["outline_variant"])
