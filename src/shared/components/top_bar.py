import tkinter as tk
from src.shared.theme.theme_manager import ThemeManager
from src.shared.theme.tokens import SPACING


class TopBar(tk.Frame):
    """Shared top bar with page title, theme toggle, and user badge."""

    def __init__(self, parent: tk.Widget, theme: ThemeManager) -> None:
        self.theme = theme
        super().__init__(parent, height=SPACING["topbar_height"], bg=theme.colors["surface_container_low"], padx=24)
        self.pack_propagate(False)

        self.title_label = tk.Label(
            self,
            text="Dashboard",
            font=theme.font(14, "bold"),
            bg=theme.colors["surface_container_low"],
            fg=theme.colors["on_surface"],
        )
        self.title_label.pack(side="left", pady=16)

        self.right_frame = tk.Frame(self, bg=theme.colors["surface_container_low"])
        self.right_frame.pack(side="right", pady=12)

        self.theme_btn = tk.Button(
            self.right_frame,
            text="Light Mode" if theme.mode == "dark" else "Dark Mode",
            relief="flat",
            bd=0,
            padx=12,
            pady=6,
            cursor="hand2",
            font=theme.font(9, "bold"),
            command=self.theme.toggle,
        )
        self.theme_btn.pack(side="left", padx=(0, 12))

        self.user_label = tk.Label(
            self.right_frame,
            text="JD",
            font=theme.font(9, "bold"),
            padx=10,
            pady=6,
        )
        self.user_label.pack(side="left")

        self.refresh_theme()
        self.theme.subscribe(self.refresh_theme)

    def set_title(self, title: str) -> None:
        self.title_label.configure(text=title)

    def set_user_initials(self, initials: str) -> None:
        self.user_label.configure(text=initials)

    def refresh_theme(self) -> None:
        if not self.winfo_exists():
            return
        c = self.theme.colors
        bg = c["surface_container_low"]
        self.configure(bg=bg)
        self.right_frame.configure(bg=bg)
        self.title_label.configure(bg=bg, fg=c["on_surface"])
        self.theme_btn.configure(
            text="Light Mode" if self.theme.mode == "dark" else "Dark Mode",
            bg=c["surface_container_high"],
            fg=c["on_surface"],
            activebackground=c["surface_container_highest"],
        )
        self.user_label.configure(bg=c["secondary_container"], fg=c["on_secondary_container"])
