import tkinter as tk
from typing import Callable, Dict, List, Tuple
import customtkinter as ctk
from src.shared.theme.theme_manager import ThemeManager
from src.shared.theme.tokens import SPACING


NAV_ITEMS: List[Tuple[str, str]] = [
    ("dashboard", "  Dashboard"),
    ("upload", "  Upload Logs"),
    ("report_history", "  Report History"),
    ("profile", "  Profile"),
]


class Sidebar(ctk.CTkFrame):
    """Modern rounded navigation sidebar with active pill highlights."""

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
        self._buttons: Dict[str, ctk.CTkButton] = {}

        c = theme.colors
        super().__init__(parent, width=SPACING["sidebar_width"], fg_color=c["surface_container_low"], corner_radius=0)
        self.pack_propagate(False)

        self.brand_frame = tk.Frame(self, bg=c["surface_container_low"], padx=20, pady=24)
        self.brand_frame.pack(fill="x")
        self.brand_title = tk.Label(
            self.brand_frame,
            text="LOG ANALYSER",
            font=theme.font(13, "bold"),
            bg=c["surface_container_low"],
            fg=c["primary"],
            anchor="w",
        )
        self.brand_title.pack(fill="x")
        self.brand_sub = tk.Label(
            self.brand_frame,
            text="AI / ML Diagnostics",
            font=theme.font(8),
            bg=c["surface_container_low"],
            fg=c["on_surface_variant"],
            anchor="w",
        )
        self.brand_sub.pack(fill="x", pady=(2, 0))

        self.nav_frame = tk.Frame(self, bg=c["surface_container_low"], padx=14, pady=8)
        self.nav_frame.pack(fill="both", expand=True)

        for route, label in NAV_ITEMS:
            btn = ctk.CTkButton(
                self.nav_frame,
                text=label,
                anchor="w",
                corner_radius=10,
                height=40,
                font=theme.font(10),
                command=lambda r=route: self.on_navigate(r),
            )
            btn.pack(fill="x", pady=4)
            self._buttons[route] = btn

        self.footer_frame = tk.Frame(self, bg=c["surface_container_low"], padx=14, pady=18)
        self.footer_frame.pack(fill="x", side="bottom")

        self.user_label = tk.Label(
            self.footer_frame,
            text="JD",
            anchor="w",
            padx=10,
            pady=6,
            font=theme.font(9, "bold"),
        )
        self.user_label.pack(fill="x", pady=(0, 8))

        self.theme_btn = ctk.CTkButton(
            self.footer_frame,
            text="Light Mode" if theme.mode == "dark" else "Dark Mode",
            anchor="w",
            corner_radius=10,
            height=36,
            font=theme.font(9),
            command=self.theme.toggle,
        )
        self.theme_btn.pack(fill="x", pady=(0, 6))

        self.sign_out_btn = ctk.CTkButton(
            self.footer_frame,
            text="Sign Out",
            anchor="w",
            corner_radius=10,
            height=36,
            font=theme.font(9, "bold"),
            command=self.on_sign_out,
        )
        self.sign_out_btn.pack(fill="x")

        self.refresh_theme()
        self.theme.subscribe(self.refresh_theme)

    def set_user_initials(self, name: str) -> None:
        self.user_label.configure(text=f"User: {name}")

    def set_active(self, route: str) -> None:
        self.active_route = route
        self.refresh_theme()

    def refresh_theme(self) -> None:
        if not self.winfo_exists():
            return
        c = self.theme.colors
        bg = c["surface_container_low"]
        self.configure(fg_color=bg)
        for frame in (self.brand_frame, self.nav_frame, self.footer_frame):
            frame.configure(bg=bg)
        self.brand_title.configure(bg=bg, fg=c["primary"])
        self.brand_sub.configure(bg=bg, fg=c["on_surface_variant"])

        for route, btn in self._buttons.items():
            if route == self.active_route:
                btn.configure(
                    fg_color=c["surface_container_high"],
                    text_color=c["primary"],
                    hover_color=c["surface_container_highest"],
                    font=self.theme.font(10, "bold"),
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=c["on_surface_variant"],
                    hover_color=c["surface_container"],
                    font=self.theme.font(10),
                )

        self.theme_btn.configure(
            text="Light Mode" if self.theme.mode == "dark" else "Dark Mode",
            fg_color=c["surface_container"],
            text_color=c["on_surface"],
            hover_color=c["surface_container_high"],
        )
        self.user_label.configure(bg=bg, fg=c["on_surface_variant"])
        self.sign_out_btn.configure(
            fg_color="transparent",
            text_color=c["error"],
            hover_color=c["error_container"],
        )
