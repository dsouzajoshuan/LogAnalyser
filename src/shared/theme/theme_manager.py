import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk
from typing import Callable, Dict, List
import customtkinter as ctk
from src.shared.theme.tokens import DARK_COLORS, FONTS, LIGHT_COLORS


class ThemeManager:
    """Manages dark/light theme tokens, CustomTkinter appearance, and ttk styling."""

    def __init__(self, root: tk.Tk, initial_theme: str = "dark") -> None:
        self.root = root
        self.mode = initial_theme
        ctk.set_appearance_mode(initial_theme)
        ctk.set_default_color_theme("blue")
        self._listeners: List[Callable[[], None]] = []
        self.sans_family = self._resolve_font(FONTS["sans"], FONTS["fallback_sans"])
        self.mono_family = self._resolve_font(FONTS["mono"], FONTS["fallback_mono"])
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        self.apply_theme()

    def _resolve_font(self, preferred: str, fallback: str) -> str:
        available = set(tkfont.families(self.root))
        return preferred if preferred in available else fallback

    @property
    def colors(self) -> Dict[str, str]:
        return DARK_COLORS if self.mode == "dark" else LIGHT_COLORS

    def font(self, size: int = 10, weight: str = "normal", mono: bool = False) -> tuple:
        family = self.mono_family if mono else self.sans_family
        return (family, size + 2, weight)

    def toggle(self) -> None:
        self.mode = "light" if self.mode == "dark" else "dark"
        ctk.set_appearance_mode(self.mode)
        self.apply_theme()
        for callback in self._listeners:
            callback()

    def set_mode(self, mode: str) -> None:
        if mode in ("dark", "light") and mode != self.mode:
            self.mode = mode
            ctk.set_appearance_mode(self.mode)
            self.apply_theme()
            for callback in self._listeners:
                callback()

    def subscribe(self, callback: Callable[[], None]) -> None:
        if callback not in self._listeners:
            self._listeners.append(callback)

    def unsubscribe(self, callback: Callable[[], None]) -> None:
        if callback in self._listeners:
            self._listeners.remove(callback)

    def apply_theme(self) -> None:
        c = self.colors
        self.root.configure(bg=c["background"])

        self.style.configure(".", background=c["background"], foreground=c["on_background"], font=self.font(10))
        self.style.configure("TFrame", background=c["background"])
        self.style.configure("Surface.TFrame", background=c["surface_container"])
        self.style.configure("SurfaceLow.TFrame", background=c["surface_container_low"])
        self.style.configure("TLabel", background=c["background"], foreground=c["on_background"], font=self.font(10))
        self.style.configure("Muted.TLabel", background=c["background"], foreground=c["on_surface_variant"], font=self.font(9))

        self.style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        self.style.configure(
            "Treeview",
            background=c["surface_container_low"],
            foreground=c["on_surface"],
            fieldbackground=c["surface_container_low"],
            borderwidth=0,
            relief="flat",
            rowheight=36,
            font=self.font(10),
        )
        self.style.configure(
            "Treeview.Heading",
            background=c["surface_container_high"],
            foreground=c["on_surface_variant"],
            borderwidth=0,
            font=self.font(9, "bold"),
        )
        self.style.map("Treeview", background=[("selected", c["surface_container_highest"])])

        self.style.configure(
            "TScrollbar",
            background=c["surface_container_high"],
            troughcolor=c["surface_container_low"],
            borderwidth=0,
            arrowsize=12,
        )
