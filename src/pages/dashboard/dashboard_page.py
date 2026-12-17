import tkinter as tk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np
from src.pages.dashboard.dashboard_state import DashboardState
from src.shared.components.badge import Badge
from src.shared.components.card import Card
from src.shared.services.report_service import ReportService
from src.shared.theme.theme_manager import ThemeManager
from src.shared.utils.formatters import format_health_label


class DashboardPage(tk.Frame):
    """Dashboard page: stat cards, health score, Matplotlib charts, heatmap, anomalies, and recent incidents."""

    def __init__(self, parent: tk.Widget, theme: ThemeManager, report_service: ReportService) -> None:
        self.theme = theme
        self.state = DashboardState(report_service)
        super().__init__(parent, bg=theme.colors["background"])

        self.metrics = self.state.load()
        self.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self.grid_rowconfigure(1, weight=2)
        self.grid_rowconfigure(2, weight=1)

        self._build_stat_cards()
        self._build_charts()
        self._build_bottom_lists()

    def _build_stat_cards(self) -> None:
        c = self.theme.colors
        m = self.metrics
        health_label = format_health_label(m.health_score)
        health_variant = {"Healthy": "healthy", "Warning": "warning", "Critical": "critical"}[health_label]

        stats = [
            ("Health Score", f"{m.health_score}%", health_label, health_variant),
            ("Logs Analyzed", str(m.total_logs_analyzed), "Total", "primary"),
            ("Critical Errors", str(m.critical_errors), "Action Needed", "critical"),
            ("Fix Success Rate", f"{m.fix_success_rate}%", "Verified", "healthy"),
        ]
        for idx, (title, value, badge_txt, variant) in enumerate(stats):
            card = Card(self, self.theme, padding=16)
            card.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 12, 0), pady=(0, 16))
            tk.Label(card, text=title, font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(anchor="w")
            row = tk.Frame(card, bg=c["surface_container"])
            row.pack(fill="x", pady=(6, 0))
            tk.Label(row, text=value, font=self.theme.font(20, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(side="left")
            Badge(row, self.theme, text=badge_txt, variant=variant).pack(side="right")

    def _build_charts(self) -> None:
        c = self.theme.colors
        m = self.metrics
        charts_frame = tk.Frame(self, bg=c["background"])
        charts_frame.grid(row=1, column=0, columnspan=4, sticky="nsew", pady=(0, 16))
        charts_frame.grid_columnconfigure((0, 1, 2), weight=1)
        charts_frame.grid_rowconfigure(0, weight=1)

        # 1. Errors Over Time
        c1 = Card(charts_frame, self.theme, padding=12)
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        fig1 = Figure(figsize=(4, 2.4), dpi=90, facecolor=c["surface_container"])
        ax1 = fig1.add_subplot(111, facecolor=c["surface_container_low"])
        ax1.plot(m.time_labels, m.errors_over_time, color=c["cyan_glow"], marker="o", linewidth=2)
        ax1.set_title("Errors Over Time", color=c["on_surface"], fontsize=10, fontweight="bold")
        ax1.tick_params(colors=c["on_surface_variant"], labelsize=8)
        fig1.tight_layout()
        FigureCanvasTkAgg(fig1, master=c1).get_tk_widget().pack(fill="both", expand=True)

        # 2. Top Error Types
        c2 = Card(charts_frame, self.theme, padding=12)
        c2.grid(row=0, column=1, sticky="nsew", padx=(0, 12))
        fig2 = Figure(figsize=(4, 2.4), dpi=90, facecolor=c["surface_container"])
        ax2 = fig2.add_subplot(111, facecolor=c["surface_container_low"])
        labels, counts = zip(*m.top_error_types)
        ax2.barh(labels, counts, color=c["violet_glow"])
        ax2.set_title("Top Error Types", color=c["on_surface"], fontsize=10, fontweight="bold")
        ax2.tick_params(colors=c["on_surface_variant"], labelsize=8)
        fig2.tight_layout()
        FigureCanvasTkAgg(fig2, master=c2).get_tk_widget().pack(fill="both", expand=True)

        # 3. Error Heatmap
        c3 = Card(charts_frame, self.theme, padding=12)
        c3.grid(row=0, column=2, sticky="nsew")
        fig3 = Figure(figsize=(4, 2.4), dpi=90, facecolor=c["surface_container"])
        ax3 = fig3.add_subplot(111, facecolor=c["surface_container_low"])
        ax3.imshow(np.array(m.heatmap_matrix), cmap="magma", aspect="auto")
        ax3.set_title("Activity Heatmap", color=c["on_surface"], fontsize=10, fontweight="bold")
        ax3.tick_params(colors=c["on_surface_variant"], labelsize=8)
        fig3.tight_layout()
        FigureCanvasTkAgg(fig3, master=c3).get_tk_widget().pack(fill="both", expand=True)

    def _build_bottom_lists(self) -> None:
        c = self.theme.colors
        m = self.metrics
        bottom = tk.Frame(self, bg=c["background"])
        bottom.grid(row=2, column=0, columnspan=4, sticky="nsew")
        bottom.grid_columnconfigure((0, 1), weight=1)
        bottom.grid_rowconfigure(0, weight=1)

        anom_card = Card(bottom, self.theme, padding=16)
        anom_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        tk.Label(anom_card, text="Anomalies Detected (Isolation Forest)", font=self.theme.font(11, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(anchor="w", pady=(0, 8))
        for anom in m.anomalies:
            row = tk.Frame(anom_card, bg=c["surface_container"], pady=4)
            row.pack(fill="x")
            Badge(row, self.theme, text=anom.severity, variant=anom.severity.lower()).pack(side="left", padx=(0, 8))
            tk.Label(row, text=anom.pattern, font=self.theme.font(9, mono=True), bg=c["surface_container"], fg=c["on_surface"]).pack(side="left")
            tk.Label(row, text=f"{anom.count}x", font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(side="right")

        inc_card = Card(bottom, self.theme, padding=16)
        inc_card.grid(row=0, column=1, sticky="nsew")
        tk.Label(inc_card, text="Recent Incidents", font=self.theme.font(11, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(anchor="w", pady=(0, 8))
        for inc in m.recent_incidents:
            row = tk.Frame(inc_card, bg=c["surface_container"], pady=4)
            row.pack(fill="x")
            Badge(row, self.theme, text=inc.severity, variant=inc.severity.lower()).pack(side="left", padx=(0, 8))
            tk.Label(row, text=inc.title, font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(side="left")
            tk.Label(row, text=inc.timestamp, font=self.theme.font(8), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(side="right")
