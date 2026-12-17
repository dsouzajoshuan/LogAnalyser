import json
import urllib.error
import urllib.request
from typing import List
from src.shared.models.types import (
    ChatMessage,
    DashboardMetrics,
    IncidentReport,
)
from src.shared.services.supabase_client import get_supabase_client


class ReportService:
    """Report, dashboard, JSONL/Supabase feedback, and local Ollama AI chat service."""

    def __init__(self, feedback_path: str = "feedback.jsonl") -> None:
        self.feedback_path = feedback_path
        self._client = get_supabase_client()
        self._reports: List[IncidentReport] = []

    def add_report(self, report: IncidentReport) -> None:
        self._reports.insert(0, report)

    def get_dashboard_metrics(self) -> DashboardMetrics:
        total = len(self._reports)
        if total == 0:
            return DashboardMetrics(
                health_score=100,
                total_logs_analyzed=0,
                critical_errors=0,
                anomalies_detected=0,
                fix_success_rate=0,
                errors_over_time=[0, 0, 0, 0, 0, 0, 0],
                time_labels=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
                top_error_types=[("None", 0)],
                heatmap_matrix=[[0, 0, 0, 0, 0, 0]],
                anomalies=[],
                recent_incidents=[],
            )

        critical = sum(1 for r in self._reports if r.severity == "Critical")
        avg_health = int(sum(r.health_score for r in self._reports) / total)
        yes_count = sum(1 for r in self._reports if r.feedback == "Yes")
        rated_count = sum(1 for r in self._reports if r.feedback is not None)
        fix_rate = int((yes_count / rated_count) * 100) if rated_count else 0

        return DashboardMetrics(
            health_score=avg_health,
            total_logs_analyzed=total,
            critical_errors=critical,
            anomalies_detected=critical,
            fix_success_rate=fix_rate,
            errors_over_time=[0, 0, 0, 0, 0, 0, critical],
            time_labels=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
            top_error_types=[(r.app_name, 1) for r in self._reports[:4]],
            heatmap_matrix=[[critical, 0, 0, 0, 0, 0]],
            anomalies=[],
            recent_incidents=list(self._reports[:5]),
        )

    def get_reports(self, search: str = "", severity: str = "All") -> List[IncidentReport]:
        results = self._reports
        if severity != "All":
            results = [r for r in results if r.severity == severity]
        if search.strip():
            q = search.strip().lower()
            results = [r for r in results if q in r.title.lower() or q in r.app_name.lower()]
        return list(results)

    def submit_feedback(self, report_id: str, verdict: str) -> None:
        for report in self._reports:
            if report.id == report_id:
                report.feedback = verdict
                break
        entry = {"report_id": report_id, "verdict": verdict}
        with open(self.feedback_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")
        if self._client is not None:
            try:
                self._client.table("feedback").insert(entry).execute()
            except Exception:
                pass

    def ask_ai_chat(self, report: IncidentReport, question: str) -> ChatMessage:
        prompt = (
            f"Incident: {report.title}\n"
            f"Root cause: {report.root_cause_layer2}\n"
            f"Question: {question}\n"
            "Answer concisely:"
        )
        try:
            req = urllib.request.Request(
                "http://localhost:11434/api/generate",
                data=json.dumps({"model": "llama3.2", "prompt": prompt, "stream": False}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                answer = data.get("response", "").strip() or "No response from Ollama."
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            answer = f"Ollama (llama3.2) is not reachable at localhost:11434 ({exc})."

        return ChatMessage(
            sender="assistant",
            text=answer,
            timestamp="Just now",
            cited_lines=report.cited_lines_layer3[:1],
        )
