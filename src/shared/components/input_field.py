import tkinter as tk
from src.shared.theme.theme_manager import ThemeManager


class LabeledInput(tk.Frame):
    """Labeled single-line input field with optional password masking."""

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
        super().__init__(parent, bg=theme.colors["surface_container"])
        self.var = tk.StringVar()

        self.label_widget = tk.Label(
            self,
            text=label,
            anchor="w",
            font=theme.font(9, "bold"),
            bg=theme.colors["surface_container"],
            fg=theme.colors["on_surface_variant"],
        )
        self.label_widget.pack(fill="x", pady=(0, 4))

        self.entry = tk.Entry(
            self,
            textvariable=self.var,
            show=show,
            relief="flat",
            bd=0,
            font=theme.font(10, mono=mono),
            insertbackground=theme.colors["primary"],
        )
        self.entry.pack(fill="x", ipady=8, ipadx=8)
        if placeholder:
            self.var.set(placeholder)

        self.refresh_theme()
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
            bg=c["surface_container_lowest"],
            fg=c["on_surface"],
            insertbackground=c["primary"],
            highlightbackground=c["outline_variant"],
            highlightthickness=1,
        )
