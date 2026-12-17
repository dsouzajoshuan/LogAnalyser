import tkinter as tk
import customtkinter as ctk
from src.shared.theme.theme_manager import ThemeManager


class LabeledInput(tk.Frame):
    """Modern rounded labeled input field."""

    def __init__(
        self,
        parent: tk.Widget,
        theme: ThemeManager,
        label: str,
        show: str = "",
        placeholder: str = "",
        mono: bool = False,
    ) -> None:
        self.theme = theme
        c = theme.colors
        super().__init__(parent, bg=c["surface_container"])
        self.var = tk.StringVar()

        self.label_widget = tk.Label(
            self,
            text=label,
            anchor="w",
            font=theme.font(9, "bold"),
            bg=c["surface_container"],
            fg=c["on_surface_variant"],
        )
        self.label_widget.pack(fill="x", pady=(0, 4))

        self.entry = ctk.CTkEntry(
            self,
            textvariable=self.var,
            show=show,
            height=38,
            corner_radius=8,
            border_width=1,
            border_color=c["outline_variant"],
            fg_color=c["surface_container_lowest"],
            text_color=c["on_surface"],
            font=theme.font(10, mono=mono),
        )
        self.entry.pack(fill="x")
        if placeholder:
            self.var.set(placeholder)

        self.theme.subscribe(self.refresh_theme)

    def get(self) -> str:
        return self.var.get()

    def set(self, value: str) -> None:
        self.var.set(value)

    def refresh_theme(self) -> None:
        if not self.winfo_exists():
            return
        c = self.theme.colors
        self.configure(bg=c["surface_container"])
        self.label_widget.configure(bg=c["surface_container"], fg=c["on_surface_variant"])
        self.entry.configure(
            border_color=c["outline_variant"],
            fg_color=c["surface_container_lowest"],
            text_color=c["on_surface"],
        )
