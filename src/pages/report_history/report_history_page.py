import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
from src.pages.report_history.report_history_state import ReportHistoryState
from src.shared.components.badge import Badge
from src.shared.components.button import AppButton
from src.shared.components.card import Card
from src.shared.components.state_view import StateView
from src.shared.services.report_service import ReportService
from src.shared.theme.theme_manager import ThemeManager


class ReportHistoryPage(tk.Frame):
    """Report History page: filterable report table, layered root-cause detail, feedback, and AI chat."""

    def __init__(self, parent: tk.Widget, theme: ThemeManager, report_service: ReportService) -> None:
        self.theme = theme
        self.state = ReportHistoryState(report_service)
        super().__init__(parent, bg=theme.colors["background"])

        self.grid_columnconfigure(0, weight=2)
        self.grid_columnconfigure(1, weight=3)
        self.grid_rowconfigure(1, weight=1)

        self._build_filter_bar()
        self._build_table_panel()
        self._build_detail_panel()
        self._refresh_table()

    def _build_filter_bar(self) -> None:
        c = self.theme.colors
        bar_outer = Card(self, self.theme, padding=12)
        bar_outer.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 16))
        bar = tk.Frame(bar_outer, bg=c["surface_container"])
        bar.pack(fill="x", padx=16, pady=10)

        tk.Label(bar, text="Search:", font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(side="left", padx=(0, 8))
        self.search_var = tk.StringVar()
        search_entry = ctk.CTkEntry(
            bar,
            textvariable=self.search_var,
            placeholder_text="Filter by title or app...",
            height=34,
            width=240,
            corner_radius=8,
            border_width=1,
            border_color=c["outline_variant"],
            fg_color=c["surface_container_lowest"],
            text_color=c["on_surface"],
            font=self.theme.font(10),
        )
        search_entry.pack(side="left", padx=(0, 16))
        search_entry.bind("<Return>", lambda _e: self._refresh_table())

        tk.Label(bar, text="Severity:", font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(side="left", padx=(0, 8))
        self.severity_var = tk.StringVar(value="All")
        ctk.CTkOptionMenu(
            bar,
            variable=self.severity_var,
            values=["All", "Critical", "High", "Medium", "Low", "Healthy"],
            command=lambda _v: self._refresh_table(),
            height=34,
            width=130,
            corner_radius=8,
            fg_color=c["surface_container_lowest"],
            button_color=c["surface_container_high"],
            button_hover_color=c["surface_container_highest"],
            text_color=c["on_surface"],
            font=self.theme.font(10),
        ).pack(side="left", padx=(0, 12))

        AppButton(bar, self.theme, text="Filter", command=self._refresh_table, variant="secondary", padx=12, pady=4).pack(side="left")

    def _build_table_panel(self) -> None:
        c = self.theme.colors
        table_outer = Card(self, self.theme, padding=12)
        table_outer.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
        self.table_card = tk.Frame(table_outer, bg=c["surface_container"])
        self.table_card.pack(fill="both", expand=True, padx=14, pady=14)

        self.tree = ttk.Treeview(self.table_card, columns=("title", "app", "severity", "score"), show="headings", selectmode="browse")
        self.tree.heading("title", text="Incident")
        self.tree.heading("app", text="App")
        self.tree.heading("severity", text="Severity")
        self.tree.heading("score", text="Health")
        self.tree.column("title", width=210)
        self.tree.column("app", width=100)
        self.tree.column("severity", width=80)
        self.tree.column("score", width=60)
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)

    def _build_detail_panel(self) -> None:
        c = self.theme.colors
        detail_outer = Card(self, self.theme, padding=20)
        detail_outer.grid(row=1, column=1, sticky="nsew")
        self.detail_card = tk.Frame(detail_outer, bg=c["surface_container"])
        self.detail_card.pack(fill="both", expand=True, padx=18, pady=16)

    def _refresh_table(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        reports = self.state.load_reports(self.search_var.get(), self.severity_var.get())
        for rep in reports:
            self.tree.insert("", "end", iid=rep.id, values=(rep.title, rep.app_name, rep.severity, f"{rep.health_score}%"))
        if reports:
            self.tree.selection_set(reports[0].id)
        self._render_detail()

    def _on_row_select(self, _event: tk.Event) -> None:
        sel = self.tree.selection()
        if sel:
            self.state.select_report(sel[0])
            self._render_detail()

    def _render_detail(self) -> None:
        c = self.theme.colors
        for child in self.detail_card.winfo_children():
            child.destroy()

        rep = self.state.selected_report
        if rep is None:
            StateView(self.detail_card, self.theme, state="empty", title="No Reports Found", message="Try adjusting your search or severity filter.").pack(fill="both", expand=True)
            return

        header = tk.Frame(self.detail_card, bg=c["surface_container"])
        header.pack(fill="x", pady=(0, 10))
        tk.Label(header, text=rep.title, font=self.theme.font(13, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(side="left")
        Badge(header, self.theme, text=f"{rep.confidence} Confidence", variant="primary").pack(side="right")

        tk.Label(self.detail_card, text=f"Summary: {rep.summary_layer1}", font=self.theme.font(10), bg=c["surface_container"], fg=c["on_surface"], wraplength=540, justify="left").pack(anchor="w", pady=(0, 6))
        tk.Label(self.detail_card, text=f"Root Cause: {rep.root_cause_layer2}", font=self.theme.font(9), bg=c["surface_container"], fg=c["on_surface_variant"], wraplength=540, justify="left").pack(anchor="w", pady=(0, 8))

        lines_box = tk.Text(self.detail_card, height=3, relief="flat", bd=0, bg=c["surface_container_lowest"], fg=c["primary"], font=self.theme.font(9, mono=True), padx=8, pady=6)
        lines_box.insert("1.0", "\n".join(rep.cited_lines_layer3))
        lines_box.configure(state="disabled")
        lines_box.pack(fill="x", pady=(0, 10))

        tk.Label(self.detail_card, text="Suggested Fix Steps", font=self.theme.font(10, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(anchor="w", pady=(0, 4))
        for step in rep.fix_steps:
            txt = f"{step.step_number}. {step.title}: {step.command_or_action}"
            tk.Label(self.detail_card, text=txt, font=self.theme.font(9), bg=c["surface_container"], fg=c["on_surface"], wraplength=540, justify="left").pack(anchor="w")
            if step.is_risky and step.warning:
                tk.Label(self.detail_card, text=f"   ⚠ {step.warning}", font=self.theme.font(8, "bold"), bg=c["surface_container"], fg=c["warning"]).pack(anchor="w")

        fb_row = tk.Frame(self.detail_card, bg=c["surface_container"], pady=8)
        fb_row.pack(fill="x")
        tk.Label(fb_row, text="Did this fix work?", font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(side="left", padx=(0, 8))
        for verdict in ("Yes", "Partly", "No"):
            AppButton(fb_row, self.theme, text=verdict, command=lambda v=verdict: self._on_feedback(v), variant="secondary", padx=10, pady=3).pack(side="left", padx=3)
        self.fb_status = tk.Label(fb_row, text=f"Saved: {rep.feedback}" if rep.feedback else "", font=self.theme.font(9), bg=c["surface_container"], fg=c["success"])
        self.fb_status.pack(side="left", padx=8)

        tk.Label(self.detail_card, text="AI Assistant", font=self.theme.font(10, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(anchor="w", pady=(8, 4))

        chat_input_row = tk.Frame(self.detail_card, bg=c["surface_container"])
        chat_input_row.pack(side="bottom", fill="x", pady=(6, 0))
        self.chat_entry = ctk.CTkEntry(
            chat_input_row,
            placeholder_text="Ask a follow-up question about this incident...",
            height=36,
            corner_radius=8,
            border_width=1,
            border_color=c["outline_variant"],
            fg_color=c["surface_container_lowest"],
            text_color=c["on_surface"],
            font=self.theme.font(9),
        )
        self.chat_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.chat_entry.bind("<Return>", lambda _e: self._send_chat())
        AppButton(chat_input_row, self.theme, text="Ask", command=self._send_chat, variant="primary", padx=14, pady=4).pack(side="right")

        self.chat_scroll = ctk.CTkScrollableFrame(
            self.detail_card,
            height=120,
            corner_radius=10,
            border_width=1,
            border_color=c["outline_variant"],
            fg_color=c["surface_container_lowest"],
        )
        self.chat_scroll.pack(fill="both", expand=True, pady=(0, 4))
        self._thinking_bubble: ctk.CTkFrame | None = None

        if self.state.chat_history:
            for msg in self.state.chat_history:
                self._add_bubble(msg.text, is_user=(msg.sender == "user"))
        else:
            self._add_bubble(
                f"Hi! I've loaded '{rep.title}' ({rep.severity}). Ask me anything about what happened or how to fix it.",
                is_user=False,
            )

    def _on_feedback(self, verdict: str) -> None:
        self.state.submit_feedback(verdict)
        self.fb_status.configure(text=f"Saved: {verdict}")

    def _send_chat(self) -> None:
        q = self.chat_entry.get().strip()
        if not q:
            return
        self.chat_entry.delete(0, "end")
        self._add_bubble(q, is_user=True)
        self._thinking_bubble = self._add_bubble("Thinking...", is_user=False)
        self.state.ask_ai(q, lambda msg: self.after(0, lambda m=msg: self._on_ai_reply(m.text)))

    def _on_ai_reply(self, text: str) -> None:
        if not self.winfo_exists() or not self.chat_scroll.winfo_exists():
            return
        if self._thinking_bubble is not None and self._thinking_bubble.winfo_exists():
            self._thinking_bubble.destroy()
            self._thinking_bubble = None
        self._add_bubble(text, is_user=False)

    def _add_bubble(self, text: str, is_user: bool) -> ctk.CTkFrame:
        c = self.theme.colors
        bubble = ctk.CTkFrame(
            self.chat_scroll,
            corner_radius=12,
            fg_color=c["secondary_container"] if is_user else c["surface_container_high"],
        )
        bubble.pack(anchor="e" if is_user else "w", pady=4, padx=6)
        lbl = ctk.CTkLabel(
            bubble,
            text=text,
            text_color=c["on_secondary_container"] if is_user else c["on_surface"],
            font=self.theme.font(9),
            wraplength=380,
            justify="left",
        )
        lbl.pack(padx=12, pady=7)
        self.chat_scroll.after(20, lambda: self.chat_scroll._parent_canvas.yview_moveto(1.0))
        return bubble
