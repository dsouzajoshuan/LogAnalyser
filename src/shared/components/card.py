import tkinter as tk
from src.shared.theme.theme_manager import ThemeManager


class Card(tk.Frame):
    """Themed surface container card with optional padding and border."""

    def __init__(self, parent: tk.Widget, theme: ThemeManager, padding: int = 16, elevated: bool = False) -> None:
        c = theme.colors
        bg = c["surface_container_high"] if elevated else c["surface_container"]
        super().__init__(
            parent,
            bg=bg,
            highlightbackground=c["outline_variant"],
            highlightthickness=1,
            padx=padding,
            pady=padding,
        )
        self.theme = theme
        self.elevated = elevated
        self.theme.subscribe(self.refresh_theme)

    def refresh_theme(self) -> None:
        if not self.winfo_exists():
            return
        c = self.theme.colors
        bg = c["surface_container_high"] if self.elevated else c["surface_container"]
        self.configure(bg=bg, highlightbackground=c["outline_variant"])
