import tkinter as tk
from typing import Callable, Optional
from src.shared.theme.theme_manager import ThemeManager


class AppButton(tk.Button):
    """Themed flat button with primary, secondary, ghost, and danger variants."""

    def __init__(
        self,
        parent: tk.Widget,
        theme: ThemeManager,
        text: str,
        command: Optional[Callable[[], None]] = None,
        variant: str = "primary",
        padx: int = 16,
        pady: int = 8,
    ) -> None:
        self.theme = theme
        self.variant = variant
        super().__init__(
            parent,
            text=text,
            command=command,
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=padx,
            pady=pady,
            font=theme.font(10, "bold" if variant == "primary" else "normal"),
        )
        self.refresh_theme()
        self.theme.subscribe(self.refresh_theme)

    def refresh_theme(self) -> None:
        if not self.winfo_exists():
            return
        c = self.theme.colors
        mapping = {
            "primary": (c["primary_container"], c["on_primary_container"], c["primary"]),
            "secondary": (c["surface_container_high"], c["on_surface"], c["surface_container_highest"]),
            "ghost": (c["surface_container"], c["on_surface_variant"], c["surface_container_high"]),
            "danger": (c["error_container"], c["on_error_container"], c["error"]),
        }
        bg, fg, active_bg = mapping.get(self.variant, mapping["primary"])
        self.configure(bg=bg, fg=fg, activebackground=active_bg, activeforeground=fg)
