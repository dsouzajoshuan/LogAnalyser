import tkinter as tk
from typing import Callable
from src.pages.login.login_state import LoginState
from src.shared.components.button import AppButton
from src.shared.components.card import Card
from src.shared.components.input_field import LabeledInput
from src.shared.models.types import User
from src.shared.services.auth_service import AuthService
from src.shared.theme.theme_manager import ThemeManager


class LoginPage(tk.Frame):
    """Login page with Sign In, Sign Up, and Forgot Password modes (no sidebar or top bar)."""

    def __init__(
        self,
        parent: tk.Widget,
        theme: ThemeManager,
        auth_service: AuthService,
        on_authenticated: Callable[[User], None],
    ) -> None:
        self.theme = theme
        self.state = LoginState(auth_service, on_authenticated)
        super().__init__(parent, bg=theme.colors["background"])

        self.card = Card(self, theme, padding=32, elevated=False, width=440)
        self.card.place(relx=0.5, rely=0.5, anchor="center")

        inner = tk.Frame(self.card, bg=theme.colors["surface_container"])
        inner.pack(fill="both", expand=True, padx=28, pady=28)

        self.brand = tk.Label(
            inner,
            text="LOG ANALYSER",
            font=theme.font(16, "bold"),
            bg=theme.colors["surface_container"],
            fg=theme.colors["primary"],
        )
        self.brand.pack(anchor="w")

        self.subtitle = tk.Label(
            inner,
            text="AI/ML-powered error diagnosis & safe fixes",
            font=theme.font(9),
            bg=theme.colors["surface_container"],
            fg=theme.colors["on_surface_variant"],
        )
        self.subtitle.pack(anchor="w", pady=(2, 20))

        self.form_container = tk.Frame(inner, bg=theme.colors["surface_container"])
        self.form_container.pack(fill="x")

        self.status_label = tk.Label(
            inner,
            text="",
            font=theme.font(9),
            bg=theme.colors["surface_container"],
            fg=theme.colors["error"],
            wraplength=350,
            justify="left",
        )
        self.status_label.pack(fill="x", pady=(8, 0))

        self._render_form()
        self.theme.subscribe(self.refresh_theme)

    def _clear_form(self) -> None:
        for child in self.form_container.winfo_children():
            child.destroy()
        self.status_label.configure(text="")

    def _render_form(self) -> None:
        self._clear_form()
        c = self.theme.colors
        mode = self.state.mode

        if mode == "signup":
            self.name_input = LabeledInput(self.form_container, self.theme, "Full Name")
            self.name_input.pack(fill="x", pady=(0, 12))

        self.email_input = LabeledInput(self.form_container, self.theme, "Email")
        self.email_input.pack(fill="x", pady=(0, 12))

        if mode != "forgot":
            self.password_input = LabeledInput(self.form_container, self.theme, "Password", show="*")
            self.password_input.pack(fill="x", pady=(0, 16))

        btn_text = {"signin": "Sign In", "signup": "Create Account", "forgot": "Send Reset Link"}[mode]
        AppButton(self.form_container, self.theme, text=btn_text, command=self._on_submit, variant="primary").pack(fill="x", pady=(0, 12))

        links = tk.Frame(self.form_container, bg=c["surface_container"])
        links.pack(fill="x")
        if mode != "signin":
            AppButton(links, self.theme, text="Back to Sign In", command=lambda: self._switch_mode("signin"), variant="ghost").pack(side="left")
        if mode == "signin":
            AppButton(links, self.theme, text="Create Account", command=lambda: self._switch_mode("signup"), variant="ghost").pack(side="left")
            AppButton(links, self.theme, text="Forgot Password?", command=lambda: self._switch_mode("forgot"), variant="ghost").pack(side="right")

    def _switch_mode(self, mode: str) -> None:
        self.state.mode = mode
        self._render_form()

    def _on_submit(self) -> None:
        c = self.theme.colors
        if self.state.mode == "signin":
            err = self.state.submit_signin(self.email_input.get(), self.password_input.get())
            if err:
                self.status_label.configure(text=err, fg=c["error"])
        elif self.state.mode == "signup":
            err = self.state.submit_signup(self.name_input.get(), self.email_input.get(), self.password_input.get())
            if err:
                self.status_label.configure(text=err, fg=c["error"])
        else:
            ok, msg = self.state.submit_forgot(self.email_input.get())
            self.status_label.configure(text=msg, fg=c["success"] if ok else c["error"])

    def refresh_theme(self) -> None:
        if not self.winfo_exists():
            return
        c = self.theme.colors
        self.configure(bg=c["background"])
        self.brand.configure(bg=c["surface_container"], fg=c["primary"])
        self.subtitle.configure(bg=c["surface_container"], fg=c["on_surface_variant"])
        self.form_container.configure(bg=c["surface_container"])
        self.status_label.configure(bg=c["surface_container"])
