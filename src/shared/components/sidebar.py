import tkinter as tk
from typing import Callable, Dict, List, Tuple
from src.shared.theme.theme_manager import ThemeManager
from src.shared.theme.tokens import SPACING


NAV_ITEMS: List[Tuple[str, str]] = [
    ("dashboard", "Dashboard"),
    ("upload", "Upload Logs"),
    ("report_history", "Report History"),
    ("profile", "Profile"),
]


class Sidebar(tk.Frame):
    """Shared navigation sidebar reused across all authenticated pages."""

    def __init__(
        self,
        parent: tk.Widget,
        theme: ThemeManager,
        on_navigate: Callable[[str], None],
        on_sign_out: Callable[[], None],
    ) -> None:
        self.theme = theme
        self.on_navigate = on_navigate
        self.on_sign_out = on_sign_out
        self.active_route = "dashboard"
        self._buttons: Dict[str, tk.Button] = {}

        super().__init__(parent, width=SPACING["sidebar_width"], bg=theme.colors["surface_container_low"])
        self.pack_propagate(False)

        self.brand_frame = tk.Frame(self, bg=theme.colors["surface_container_low"], padx=20, pady=20)
        self.brand_frame.pack(fill="x")
        self.brand_title = tk.Label(
            self.brand_frame,
            text="LOG ANALYSER",
            font=theme.font(12, "bold"),
            bg=theme.colors["surface_container_low"],
            fg=theme.colors["primary"],
            anchor="w",
        )
        self.brand_title.pack(fill="x")
        self.brand_sub = tk.Label(
            self.brand_frame,
            text="AI / ML Diagnostics",
            font=theme.font(8),
            bg=theme.colors["surface_container_low"],
            fg=theme.colors["on_surface_variant"],
            anchor="w",
        )
        self.brand_sub.pack(fill="x")

        self.nav_frame = tk.Frame(self, bg=theme.colors["surface_container_low"], padx=12, pady=8)
        self.nav_frame.pack(fill="both", expand=True)

        for route, label in NAV_ITEMS:
            btn = tk.Button(
                self.nav_frame,
                text=label,
                anchor="w",
                relief="flat",
                bd=0,
                padx=14,
                pady=10,
                cursor="hand2",
                font=theme.font(10),
                command=lambda r=route: self.on_navigate(r),
            )
            btn.pack(fill="x", pady=3)
            self._buttons[route] = btn

        self.footer_frame = tk.Frame(self, bg=theme.colors["surface_container_low"], padx=12, pady=16)
        self.footer_frame.pack(fill="x", side="bottom")
        self.sign_out_btn = tk.Button(
            self.footer_frame,
            text="Sign Out",
            anchor="w",
            relief="flat",
            bd=0,
            padx=14,
            pady=10,
            cursor="hand2",
            font=theme.font(10),
            command=self.on_sign_out,
        )
        self.sign_out_btn.pack(fill="x")

        self.refresh_theme()
        self.theme.subscribe(self.refresh_theme)

    def set_active(self, route: str) -> None:
        self.active_route = route
        self.refresh_theme()

    def refresh_theme(self) -> None:
        if not self.winfo_exists():
            return
        c = self.theme.colors
        bg = c["surface_container_low"]
        self.configure(bg=bg)
        for frame in (self.brand_frame, self.nav_frame, self.footer_frame):
            frame.configure(bg=bg)
        self.brand_title.configure(bg=bg, fg=c["primary"])
        self.brand_sub.configure(bg=bg, fg=c["on_surface_variant"])

        for route, btn in self._buttons.items():
            if route == self.active_route:
                btn.configure(
                    bg=c["surface_container_high"],
                    fg=c["primary"],
                    activebackground=c["surface_container_highest"],
                    activeforeground=c["primary"],
                    font=self.theme.font(10, "bold"),
                )
            else:
                btn.configure(
                    bg=bg,
                    fg=c["on_surface_variant"],
                    activebackground=c["surface_container"],
                    activeforeground=c["on_surface"],
                    font=self.theme.font(10),
                )

        self.sign_out_btn.configure(
            bg=bg,
            fg=c["error"],
            activebackground=c["error_container"],
            activeforeground=c["on_error_container"],
        )
