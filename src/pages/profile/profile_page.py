import tkinter as tk
import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from src.pages.profile.profile_state import ProfileState
from src.shared.components.badge import Badge
from src.shared.components.button import AppButton
from src.shared.components.card import Card
from src.shared.services.auth_service import AuthService
from src.shared.services.profile_service import ProfileService
from src.shared.theme.theme_manager import ThemeManager


class ProfilePage(tk.Frame):
    """Profile page: account details, preferences, and monthly activity chart."""

    def __init__(
        self,
        parent: tk.Widget,
        theme: ThemeManager,
        auth_service: AuthService,
        profile_service: ProfileService,
    ) -> None:
        self.theme = theme
        self.state = ProfileState(auth_service, profile_service)
        super().__init__(parent, bg=theme.colors["background"])

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_left()
        self._build_right()

    def _build_left(self) -> None:
        c = self.theme.colors
        left = tk.Frame(self, bg=c["background"])
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 16))

        user = self.state.get_user()
        prefs = self.state.get_preferences()

        acct_outer = Card(left, self.theme, padding=20)
        acct_outer.pack(fill="x", pady=(0, 16))
        acct_card = tk.Frame(acct_outer, bg=c["surface_container"])
        acct_card.pack(fill="both", expand=True, padx=20, pady=20)

        if user:
            hero = tk.Frame(acct_card, bg=c["surface_container"])
            hero.pack(fill="x", pady=(0, 14))

            avatar = ctk.CTkFrame(
                hero,
                width=64,
                height=64,
                corner_radius=32,
                fg_color=c["secondary_container"],
            )
            avatar.pack(side="left", padx=(0, 16))
            avatar.pack_propagate(False)
            ctk.CTkLabel(
                avatar,
                text=user.avatar_initials,
                text_color=c["on_secondary_container"],
                font=self.theme.font(18, "bold"),
            ).place(relx=0.5, rely=0.5, anchor="center")

            info = tk.Frame(hero, bg=c["surface_container"])
            info.pack(side="left", fill="both", expand=True)
            tk.Label(info, text=user.name, font=self.theme.font(15, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(anchor="w")
            tk.Label(info, text=user.email, font=self.theme.font(10), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(anchor="w", pady=(2, 6))
            Badge(info, self.theme, text=user.role, variant="secondary").pack(anchor="w")

            tk.Frame(acct_card, height=1, bg=c["outline_variant"]).pack(fill="x", pady=(4, 12))
            meta_row = tk.Frame(acct_card, bg=c["surface_container"])
            meta_row.pack(fill="x")
            tk.Label(meta_row, text="Status: Active", font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["success"]).pack(side="left")
            tk.Label(meta_row, text=f"User ID: {user.id[:8]}...", font=self.theme.font(9, mono=True), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(side="right")

        pref_outer = Card(left, self.theme, padding=20)
        pref_outer.pack(fill="both", expand=True)
        pref_card = tk.Frame(pref_outer, bg=c["surface_container"])
        pref_card.pack(fill="both", expand=True, padx=18, pady=16)
        tk.Label(pref_card, text="Preferences", font=self.theme.font(12, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(anchor="w", pady=(0, 12))

        tk.Label(pref_card, text="Default Technical Level", font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(anchor="w", pady=(0, 4))
        self.skill_var = tk.StringVar(value=prefs.default_skill_level)
        ctk.CTkOptionMenu(
            pref_card,
            variable=self.skill_var,
            values=["Beginner", "Developer", "Expert"],
            height=36,
            corner_radius=8,
            fg_color=c["surface_container_lowest"],
            button_color=c["surface_container_high"],
            button_hover_color=c["surface_container_highest"],
            text_color=c["on_surface"],
            font=self.theme.font(10),
        ).pack(fill="x", pady=(0, 14))

        self.redact_var = tk.BooleanVar(value=prefs.auto_redact_secrets)
        ctk.CTkSwitch(
            pref_card,
            text="Auto-redact secrets, IPs, and emails before AI analysis",
            variable=self.redact_var,
            progress_color=c["primary_container"],
            text_color=c["on_surface"],
            font=self.theme.font(9),
        ).pack(anchor="w", pady=(0, 14))

        tk.Label(pref_card, text=f"Local AI Model: {prefs.ollama_model} (Ollama)", font=self.theme.font(9, mono=True), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(anchor="w", pady=(0, 16))

        AppButton(pref_card, self.theme, text="Save Preferences", command=self._save_prefs, variant="primary").pack(anchor="w")
        self.save_status = tk.Label(pref_card, text="", font=self.theme.font(9), bg=c["surface_container"], fg=c["success"])
        self.save_status.pack(anchor="w", pady=(8, 0))

    def _build_right(self) -> None:
        c = self.theme.colors
        prefs = self.state.get_preferences()
        right_outer = Card(self, self.theme, padding=20)
        right_outer.grid(row=0, column=1, sticky="nsew")
        right = tk.Frame(right_outer, bg=c["surface_container"])
        right.pack(fill="both", expand=True, padx=18, pady=16)

        tk.Label(right, text="Monthly Log Analysis Activity", font=self.theme.font(12, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(anchor="w", pady=(0, 12))
        fig = Figure(figsize=(5, 3.6), dpi=100, facecolor=c["surface_container"])
        ax = fig.add_subplot(111, facecolor=c["surface_container_low"])
        bars = ax.bar(prefs.monthly_labels, prefs.monthly_activity, color=c["cyan_glow"], width=0.5)
        max_val = max(prefs.monthly_activity) if prefs.monthly_activity else 0
        ax.set_ylim(0, max(5, max_val * 1.25))
        for bar in bars:
            h = bar.get_height()
            if h > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, h + max(0.15, max_val * 0.03), f"{int(h)}", ha="center", color=c["on_surface_variant"], fontsize=8)
        ax.set_ylabel("Logs Analyzed", color=c["on_surface_variant"], fontsize=9)
        ax.tick_params(colors=c["on_surface_variant"], labelsize=9, length=0)
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        for spine in ("left", "bottom"):
            ax.spines[spine].set_color(c["outline_variant"])
            ax.spines[spine].set_linewidth(0.8)
        ax.grid(True, axis="y", linestyle="--", alpha=0.25, color=c["outline_variant"])
        fig.tight_layout(pad=1.2)
        FigureCanvasTkAgg(fig, master=right).get_tk_widget().pack(fill="both", expand=True)

    def _save_prefs(self) -> None:
        prefs = self.state.get_preferences()
        prefs.default_skill_level = self.skill_var.get()
        prefs.auto_redact_secrets = self.redact_var.get()
        self.state.save_preferences(prefs)
        self.save_status.configure(text="Preferences saved.")
