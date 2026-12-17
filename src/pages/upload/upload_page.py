import tkinter as tk
from tkinter import filedialog
from typing import Callable, List
import customtkinter as ctk
from src.pages.upload.upload_state import UploadState
from src.shared.components.animations import animate_pulse
from src.shared.components.badge import Badge
from src.shared.components.button import AppButton
from src.shared.components.card import Card
from src.shared.components.input_field import LabeledInput
from src.shared.models.types import AppContext, IncidentReport, PipelineStep
from src.shared.services.log_service import LogService
from src.shared.theme.theme_manager import ThemeManager


class UploadPage(tk.Frame):
    """Upload Logs page: file picker, paste area, app context form, and 4-step pipeline."""

    def __init__(
        self,
        parent: tk.Widget,
        theme: ThemeManager,
        log_service: LogService,
        on_analysis_complete: Callable[[IncidentReport], None],
    ) -> None:
        self.theme = theme
        self.state = UploadState(log_service)
        self.on_analysis_complete = on_analysis_complete
        super().__init__(parent, bg=theme.colors["background"])

        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(0, weight=1)

        self._build_left_column()
        self._build_right_column()

    def _build_left_column(self) -> None:
        c = self.theme.colors
        left_card = Card(self, self.theme, padding=20)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        left = tk.Frame(left_card, bg=c["surface_container"])
        left.pack(fill="both", expand=True, padx=18, pady=16)

        tk.Label(left, text="1. Log Source", font=self.theme.font(12, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(anchor="w", pady=(0, 12))

        drop_box = tk.Frame(left, bg=c["surface_container_low"], highlightbackground=c["outline_variant"], highlightthickness=1, padx=16, pady=16)
        drop_box.pack(fill="x", pady=(0, 12))

        tk.Label(drop_box, text="Select a log file (.log, .json, .txt, .gz — max 50 MB)", font=self.theme.font(10), bg=c["surface_container_low"], fg=c["on_surface"]).pack(anchor="w")
        self.file_status_label = tk.Label(drop_box, text="No file selected", font=self.theme.font(9), bg=c["surface_container_low"], fg=c["on_surface_variant"])
        self.file_status_label.pack(anchor="w", pady=(4, 10))
        AppButton(drop_box, self.theme, text="Browse File", command=self._browse_file, variant="secondary").pack(anchor="w")

        self.error_label = tk.Label(left, text="", font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["error"], wraplength=500, justify="left")
        self.error_label.pack(fill="x", pady=(0, 8))

        tk.Label(left, text="Or paste raw log lines", font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(anchor="w", pady=(4, 6))
        self.log_text = ctk.CTkTextbox(
            left,
            corner_radius=10,
            border_width=1,
            border_color=c["outline_variant"],
            fg_color=c["surface_container_lowest"],
            text_color=c["on_surface"],
            font=self.theme.font(9, mono=True),
        )
        self.log_text.pack(fill="both", expand=True)

    def _build_right_column(self) -> None:
        c = self.theme.colors
        right = tk.Frame(self, bg=c["background"])
        right.grid(row=0, column=1, sticky="nsew")

        ctx_card_outer = Card(right, self.theme, padding=20)
        ctx_card_outer.pack(fill="x", pady=(0, 16))
        ctx_card = tk.Frame(ctx_card_outer, bg=c["surface_container"])
        ctx_card.pack(fill="both", expand=True, padx=18, pady=16)

        tk.Label(ctx_card, text="2. Application Details", font=self.theme.font(12, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(anchor="w", pady=(0, 12))

        self.app_name_input = LabeledInput(ctx_card, self.theme, "Application Name")
        self.app_name_input.pack(fill="x", pady=(0, 10))

        self.stack_input = LabeledInput(ctx_card, self.theme, "Tech Stack")
        self.stack_input.pack(fill="x", pady=(0, 10))

        self.hosting_input = LabeledInput(ctx_card, self.theme, "Hosting")
        self.hosting_input.pack(fill="x", pady=(0, 10))

        tk.Label(ctx_card, text="Technical Level", font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(anchor="w", pady=(0, 4))
        self.skill_var = tk.StringVar(value="Developer")
        ctk.CTkOptionMenu(
            ctx_card,
            variable=self.skill_var,
            values=["Beginner", "Developer", "Expert"],
            height=36,
            corner_radius=8,
            fg_color=c["surface_container_lowest"],
            button_color=c["surface_container_high"],
            button_hover_color=c["surface_container_highest"],
            text_color=c["on_surface"],
            font=self.theme.font(10),
        ).pack(fill="x", pady=(0, 16))

        AppButton(ctx_card, self.theme, text="Analyze Logs", command=self._run_analysis, variant="primary").pack(fill="x")

        pipe_card_outer = Card(right, self.theme, padding=20)
        pipe_card_outer.pack(fill="both", expand=True)
        pipe_card = tk.Frame(pipe_card_outer, bg=c["surface_container"])
        pipe_card.pack(fill="both", expand=True, padx=18, pady=16)
        tk.Label(pipe_card, text="3. Analysis Pipeline", font=self.theme.font(12, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(anchor="w", pady=(0, 12))

        self.pipeline_container = tk.Frame(pipe_card, bg=c["surface_container"])
        self.pipeline_container.pack(fill="both", expand=True)
        self._render_pipeline([])

    def _browse_file(self) -> None:
        path = filedialog.askopenfilename(title="Select Log File")
        if not path:
            return
        ok, msg = self.state.select_file(path)
        if ok:
            self.file_status_label.configure(text=msg, fg=self.theme.colors["success"])
            self.error_label.configure(text="")
        else:
            self.file_status_label.configure(text="No file selected", fg=self.theme.colors["on_surface_variant"])
            self.error_label.configure(text=msg)

    def _run_analysis(self) -> None:
        if self.state.is_running:
            return
        self.error_label.configure(text="")
        context = AppContext(
            app_name=self.app_name_input.get().strip(),
            tech_stack=self.stack_input.get().strip(),
            hosting=self.hosting_input.get().strip(),
            skill_level=self.skill_var.get(),
        )
        self.state.start_analysis(
            pasted_text=self.log_text.get("1.0", "end"),
            context=context,
            on_step=lambda steps: self.after(0, lambda s=steps: self._render_pipeline(s)),
            on_complete=lambda rep: self.after(0, lambda r=rep: self.on_analysis_complete(r)),
            on_error=lambda err: self.after(0, lambda e=err: self.error_label.configure(text=e)),
        )

    def _render_pipeline(self, steps: List[PipelineStep]) -> None:
        if not self.winfo_exists() or not self.pipeline_container.winfo_exists():
            return
        c = self.theme.colors
        for child in self.pipeline_container.winfo_children():
            child.destroy()
        if not steps:
            tk.Label(self.pipeline_container, text="Ready to analyze. Upload a file or paste logs.", font=self.theme.font(9), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(anchor="w")
            return
        for step in steps:
            row = tk.Frame(self.pipeline_container, bg=c["surface_container"], pady=6)
            row.pack(fill="x")
            variant = {"done": "healthy", "running": "primary", "error": "critical"}.get(step.status, "neutral")
            badge = Badge(row, self.theme, text=step.status.upper(), variant=variant)
            badge.pack(side="left", padx=(0, 10))
            if step.status == "running":
                animate_pulse(badge, c["primary_container"], c["surface_container_high"])
            tk.Label(row, text=step.label, font=self.theme.font(9, "bold"), bg=c["surface_container"], fg=c["on_surface"]).pack(side="left")
            if step.detail:
                tk.Label(row, text=f" — {step.detail}", font=self.theme.font(9), bg=c["surface_container"], fg=c["on_surface_variant"]).pack(side="left")
