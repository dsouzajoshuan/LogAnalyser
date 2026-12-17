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
        search_entry = tk.Entry(
            bar,
            textvariable=self.search_var,
            relief="flat",
            bd=0,
            bg=c["surface_container_lowest"],
            fg=c["on_surface"],
            insertbackground=c["primary"],
            font=self.theme.font(10),
            width=30,
        )
        search_entry.pack(side="left", ipady=5, ipadx=8, padx=(0, 16))
        search_entry.bind("<Return>", lambda _e: self._refresh_table())

        tk.Label(bar, text="Severity:", font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(side="left", padx=(0, 8))
        self.severity_var = tk.StringVar(value="All")
        combo = ttk.Combobox(bar, textvariable=self.severity_var, values=["All", "Critical", "Warning", "Healthy"], state="readonly", width=12)
        combo.pack(side="left", padx=(0, 12))
        combo.bind("<<ComboboxSelected>>", lambda _e: self._refresh_table())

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

        tk.Label(self.detail_card, text="AI Assistant (pre-loaded with this incident)", font=self.theme.font(10, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(anchor="w", pady=(8, 6))
        self.chat_box = ctk.CTkTextbox(
            self.detail_card,
            height=130,
            corner_radius=10,
            border_width=1,
            border_color=c["outline_variant"],
            fg_color=c["surface_container_lowest"],
            text_color=c["on_surface"],
            font=self.theme.font(9),
            wrap="word",
        )
        self.chat_box.pack(fill="x", pady=(0, 8))
        self.chat_box.configure(state="disabled")

        chat_input_row = tk.Frame(self.detail_card, bg=c["surface_container"])
        chat_input_row.pack(fill="x")
        self.chat_var = tk.StringVar()
        chat_entry = ctk.CTkEntry(
            chat_input_row,
            textvariable=self.chat_var,
            placeholder_text="Ask a follow-up question about this incident...",
            height=36,
            corner_radius=8,
            border_width=1,
            border_color=c["outline_variant"],
            fg_color=c["surface_container_lowest"],
            text_color=c["on_surface"],
            font=self.theme.font(9),
        )
        chat_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        chat_entry.bind("<Return>", lambda _e: self._send_chat())
        AppButton(chat_input_row, self.theme, text="Ask", command=self._send_chat, variant="primary", padx=14, pady=4).pack(side="right")

    def _on_feedback(self, verdict: str) -> None:
        self.state.submit_feedback(verdict)
        self.fb_status.configure(text=f"Saved: {verdict}")

    def _send_chat(self) -> None:
        q = self.chat_var.get().strip()
        if not q:
            return
        self.chat_var.set("")
        self._append_chat(f"You: {q}")
        self._append_chat("AI: Thinking...")
        self.state.ask_ai(q, lambda msg: self.after(0, lambda m=msg: self._append_chat(f"AI: {m.text}")))

    def _append_chat(self, line: str) -> None:
        self.chat_box.configure(state="normal")
        self.chat_box.insert("end", line + "\n")
        self.chat_box.configure(state="disabled")
        self.chat_box.see("end")
