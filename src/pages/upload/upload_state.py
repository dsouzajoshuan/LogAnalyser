from concurrent.futures import ThreadPoolExecutor
import gzip
import os
from typing import Callable, List, Optional
from src.shared.models.types import AppContext, IncidentReport, PipelineStep
from src.shared.services.log_service import LogService
from src.shared.utils.formatters import format_file_size
from src.shared.utils.validators import validate_log_file


class UploadState:
    """State and background execution for log upload, validation, and analysis pipeline."""

    def __init__(self, log_service: LogService) -> None:
        self.log_service = log_service
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.selected_file_path: Optional[str] = None
        self.selected_file_info: str = ""
        self.is_running: bool = False

    def select_file(self, file_path: str) -> tuple[bool, str]:
        ok, err = validate_log_file(file_path)
        if not ok:
            self.selected_file_path = None
            self.selected_file_info = ""
            return False, err
        self.selected_file_path = file_path
        size_str = format_file_size(os.path.getsize(file_path))
        self.selected_file_info = f"{os.path.basename(file_path)} ({size_str})"
        return True, self.selected_file_info

    def read_selected_file(self) -> str:
        if not self.selected_file_path:
            return ""
        if self.selected_file_path.lower().endswith(".gz"):
            with gzip.open(self.selected_file_path, "rt", encoding="utf-8", errors="replace") as fh:
                return fh.read()
        with open(self.selected_file_path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()

    def start_analysis(
        self,
        pasted_text: str,
        context: AppContext,
        on_step: Callable[[List[PipelineStep]], None],
        on_complete: Callable[[IncidentReport], None],
        on_error: Callable[[str], None],
    ) -> None:
        raw_logs = pasted_text.strip()
        if not raw_logs and self.selected_file_path:
            try:
                raw_logs = self.read_selected_file().strip()
            except OSError as exc:
                on_error(f"Could not read file: {exc}")
                return

        if not raw_logs:
            on_error("Please upload a valid log file or paste log lines first.")
            return

        self.is_running = True

        def _worker() -> None:
            try:
                report = self.log_service.run_analysis_pipeline(raw_logs, context, on_step)
                on_complete(report)
            except Exception as exc:
                on_error(str(exc))
            finally:
                self.is_running = False

        self.executor.submit(_worker)
