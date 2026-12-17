import tkinter as tk
from typing import Callable
from src.shared.components.sidebar import Sidebar
from src.shared.components.top_bar import TopBar
from src.shared.theme.theme_manager import ThemeManager


class AppLayout(tk.Frame):
    """Main authenticated shell combining Sidebar, TopBar, and scrollable content area."""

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

        self.main_area = tk.Frame(self, bg=theme.colors["background"])
        self.main_area.pack(side="left", fill="both", expand=True)

        self.top_bar = TopBar(self.main_area, theme)
        self.top_bar.pack(fill="x")

        self.content_frame = tk.Frame(self.main_area, bg=theme.colors["background"], padx=24, pady=24)
        self.content_frame.pack(fill="both", expand=True)

        self.theme.subscribe(self.refresh_theme)

    def refresh_theme(self) -> None:
        if not self.winfo_exists():
            return
        bg = self.theme.colors["background"]
        self.configure(bg=bg)
        self.main_area.configure(bg=bg)
        self.content_frame.configure(bg=bg)
