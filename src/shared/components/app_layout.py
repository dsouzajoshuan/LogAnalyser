import tkinter as tk
from typing import Callable
from src.shared.components.sidebar import Sidebar
from src.shared.theme.theme_manager import ThemeManager


class AppLayout(tk.Frame):
    """Modern borderless shell with Sidebar and full-height content area (top bar hidden)."""

    def __init__(
        self,
        parent: tk.Widget,
        theme: ThemeManager,
        on_navigate: Callable[[str], None],
        on_sign_out: Callable[[], None],
    ) -> None:
        self.theme = theme
        super().__init__(parent, bg=theme.colors["background"])

        self.sidebar = Sidebar(self, theme, on_navigate, on_sign_out)
        self.sidebar.pack(side="left", fill="y")

        self.divider = tk.Frame(self, width=1, bg=theme.colors["outline_variant"])
        self.divider.pack(side="left", fill="y")

        self.content_frame = tk.Frame(self, bg=theme.colors["background"], padx=28, pady=24)
        self.content_frame.pack(side="left", fill="both", expand=True)

        self.theme.subscribe(self.refresh_theme)

    def refresh_theme(self) -> None:
        if not self.winfo_exists():
            return
        c = self.theme.colors
        self.configure(bg=c["background"])
        self.divider.configure(bg=c["outline_variant"])
        self.content_frame.configure(bg=c["background"])
