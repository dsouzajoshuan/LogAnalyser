from concurrent.futures import ThreadPoolExecutor
from typing import Callable, List, Optional
from src.shared.models.types import ChatMessage, IncidentReport
from src.shared.services.report_service import ReportService


class ReportHistoryState:
    """State for report filtering, selection, JSONL feedback, and AI chat."""

    def __init__(self, report_service: ReportService) -> None:
        self.report_service = report_service
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.reports: List[IncidentReport] = []
        self.selected_report: Optional[IncidentReport] = None
        self.chat_history: List[ChatMessage] = []

    def load_reports(self, search: str = "", severity: str = "All") -> List[IncidentReport]:
        self.reports = self.report_service.get_reports(search=search, severity=severity)
        if self.reports and (self.selected_report is None or self.selected_report.id not in {r.id for r in self.reports}):
            self.selected_report = self.reports[0]
        elif not self.reports:
            self.selected_report = None
        return self.reports

    def select_report(self, report_id: str) -> Optional[IncidentReport]:
        for rep in self.reports:
            if rep.id == report_id:
                self.selected_report = rep
                self.chat_history = []
                return rep
        return None

    def submit_feedback(self, verdict: str) -> None:
        if self.selected_report:
            self.report_service.submit_feedback(self.selected_report.id, verdict)

    def ask_ai(self, question: str, on_reply: Callable[[ChatMessage], None]) -> None:
        if not self.selected_report or not question.strip():
            return
        report = self.selected_report
        self.chat_history.append(ChatMessage(sender="user", text=question.strip(), timestamp="Now"))

        def _worker() -> None:
            reply = self.report_service.ask_ai_chat(report, question.strip())
            self.chat_history.append(reply)
            on_reply(reply)

        self.executor.submit(_worker)
