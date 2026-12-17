import tkinter as tk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np
from src.pages.dashboard.dashboard_state import DashboardState
from src.shared.components.animations import animate_count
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
            ("Health Score", m.health_score, "%", health_label, health_variant),
            ("Logs Analyzed", m.total_logs_analyzed, "", "Total", "primary"),
            ("Critical Errors", m.critical_errors, "", "Action Needed", "critical"),
            ("Fix Success Rate", m.fix_success_rate, "%", "Verified", "healthy"),
        ]
        for idx, (title, num_val, suffix, badge_txt, variant) in enumerate(stats):
            card = Card(self, self.theme, padding=16)
            card.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 12, 0), pady=(0, 16))
            tk.Label(card, text=title, font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(anchor="w", padx=16, pady=(14, 0))
            row = tk.Frame(card, bg=c["surface_container"])
            row.pack(fill="x", padx=16, pady=(6, 14))
            val_lbl = tk.Label(row, text=f"0{suffix}", font=self.theme.font(20, "bold"), bg=c["surface_container"], fg=c["on_surface"])
            val_lbl.pack(side="left")
            animate_count(val_lbl, num_val, suffix=suffix)
            Badge(row, self.theme, text=badge_txt, variant=variant).pack(side="right")

    def _build_charts(self) -> None:
        c = self.theme.colors
        m = self.metrics
        charts_frame = tk.Frame(self, bg=c["background"])
        charts_frame.grid(row=1, column=0, columnspan=4, sticky="nsew", pady=(0, 16))
        charts_frame.grid_columnconfigure((0, 1, 2), weight=1)
        charts_frame.grid_rowconfigure(0, weight=1)

        # 1. Errors Over Time
        c1 = Card(charts_frame, self.theme, padding=14)
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        fig1 = Figure(figsize=(4, 2.5), dpi=100, facecolor=c["surface_container"])
        ax1 = fig1.add_subplot(111, facecolor=c["surface_container_low"])
        x_idx = np.arange(len(m.time_labels))
        ax1.plot(x_idx, m.errors_over_time, color=c["cyan_glow"], marker="o", markersize=5, linewidth=2.2)
        ax1.fill_between(x_idx, m.errors_over_time, color=c["cyan_glow"], alpha=0.16)
        ax1.set_xticks(x_idx)
        ax1.set_xticklabels(m.time_labels)
        self._style_axes(ax1, "Errors Over Time", grid_axis="y")
        fig1.tight_layout(pad=1.2)
        FigureCanvasTkAgg(fig1, master=c1).get_tk_widget().pack(fill="both", expand=True)

        # 2. Top Error Types
        c2 = Card(charts_frame, self.theme, padding=14)
        c2.grid(row=0, column=1, sticky="nsew", padx=(0, 12))
        fig2 = Figure(figsize=(4, 2.5), dpi=100, facecolor=c["surface_container"])
        ax2 = fig2.add_subplot(111, facecolor=c["surface_container_low"])
        labels, counts = zip(*m.top_error_types)
        bars = ax2.barh(labels, counts, color=c["violet_glow"], height=0.55)
        max_count = max(counts) if counts else 1
        ax2.set_xlim(0, max(1, max_count) * 1.25)
        for bar in bars:
            w = bar.get_width()
            ax2.text(w + max(0.05, max_count * 0.03), bar.get_y() + bar.get_height() / 2, f"{int(w)}", va="center", color=c["on_surface_variant"], fontsize=8)
        self._style_axes(ax2, "Top Error Types", grid_axis="x")
        fig2.tight_layout(pad=1.2)
        FigureCanvasTkAgg(fig2, master=c2).get_tk_widget().pack(fill="both", expand=True)

        # 3. Error Heatmap
        c3 = Card(charts_frame, self.theme, padding=14)
        c3.grid(row=0, column=2, sticky="nsew")
        fig3 = Figure(figsize=(4, 2.5), dpi=100, facecolor=c["surface_container"])
        ax3 = fig3.add_subplot(111, facecolor=c["surface_container_low"])
        mat = np.array(m.heatmap_matrix)
        ax3.pcolormesh(mat, cmap="YlGnBu", edgecolors=c["surface_container"], linewidth=1.5, vmin=0, vmax=max(1, int(mat.max())))
        if mat.shape[0] == 4:
            ax3.set_yticks([0.5, 1.5, 2.5, 3.5])
            ax3.set_yticklabels(["Low", "Med", "High", "Crit"])
        self._style_axes(ax3, "Severity Heatmap", grid_axis=None)
        fig3.tight_layout(pad=1.2)
        FigureCanvasTkAgg(fig3, master=c3).get_tk_widget().pack(fill="both", expand=True)

    def _style_axes(self, ax, title: str, grid_axis: str | None) -> None:
        c = self.theme.colors
        ax.set_title(title, color=c["on_surface"], fontsize=10, fontweight="bold", loc="left", pad=10)
        ax.tick_params(colors=c["on_surface_variant"], labelsize=8, length=0)
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        for spine in ("left", "bottom"):
            ax.spines[spine].set_color(c["outline_variant"])
            ax.spines[spine].set_linewidth(0.8)
        if grid_axis:
            ax.grid(True, axis=grid_axis, linestyle="--", alpha=0.25, color=c["outline_variant"])

    def _build_bottom_lists(self) -> None:
        c = self.theme.colors
        m = self.metrics
        bottom = tk.Frame(self, bg=c["background"])
        bottom.grid(row=2, column=0, columnspan=4, sticky="nsew")
        bottom.grid_columnconfigure((0, 1), weight=1)
        bottom.grid_rowconfigure(0, weight=1)

        anom_card = Card(bottom, self.theme, padding=16)
        anom_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        tk.Label(anom_card, text="Anomalies Detected (Isolation Forest)", font=self.theme.font(11, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(anchor="w", padx=16, pady=(14, 8))
        if not m.anomalies:
            tk.Label(anom_card, text="No anomalies detected yet. Upload a log to analyze.", font=self.theme.font(9), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(anchor="w", padx=16, pady=4)
        for anom in m.anomalies:
            row = tk.Frame(anom_card, bg=c["surface_container"], pady=4)
            row.pack(fill="x", padx=16)
            Badge(row, self.theme, text=anom.severity, variant=anom.severity.lower()).pack(side="left", padx=(0, 8))
            tk.Label(row, text=anom.pattern, font=self.theme.font(9, mono=True), bg=c["surface_container"], fg=c["on_surface"]).pack(side="left")
            tk.Label(row, text=f"{anom.count}x", font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(side="right")

        inc_card = Card(bottom, self.theme, padding=16)
        inc_card.grid(row=0, column=1, sticky="nsew")
        tk.Label(inc_card, text="Recent Incidents", font=self.theme.font(11, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(anchor="w", padx=16, pady=(14, 8))
        for inc in m.recent_incidents:
            row = tk.Frame(inc_card, bg=c["surface_container"], pady=4)
            row.pack(fill="x")
            Badge(row, self.theme, text=inc.severity, variant=inc.severity.lower()).pack(side="left", padx=(0, 8))
            tk.Label(row, text=inc.title, font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(side="left")
            tk.Label(row, text=inc.timestamp, font=self.theme.font(8), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(side="right")
