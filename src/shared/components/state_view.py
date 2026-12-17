import tkinter as tk
from typing import Callable, Optional
from src.shared.components.button import AppButton
from src.shared.theme.theme_manager import ThemeManager


class StateView(tk.Frame):
    """Reusable loading, empty, and error state view."""

    def __init__(
        self,
        parent: tk.Widget,
        theme: ThemeManager,
        state: str,
        title: str,
        message: str,
        action_label: str = "",
        on_action: Optional[Callable[[], None]] = None,
    ) -> None:
        c = theme.colors
        super().__init__(parent, bg=c["surface_container"], padx=32, pady=40)
        icon_map = {"loading": "⏳", "empty": "📭", "error": "⚠️"}
        icon_text = icon_map.get(state, "ℹ️")

        tk.Label(self, text=icon_text, font=theme.font(24), bg=c["surface_container"], fg=c["primary"]).pack(pady=(0, 8))
        tk.Label(self, text=title, font=theme.font(13, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(pady=(0, 4))
        tk.Label(
            self,
            text=message,
            font=theme.font(10),
            bg=c["surface_container"],
            fg=c["on_surface_variant"],
            wraplength=420,
            justify="center",
        ).pack(pady=(0, 16))

        if action_label and on_action:
            AppButton(self, theme, text=action_label, command=on_action, variant="primary").pack()
