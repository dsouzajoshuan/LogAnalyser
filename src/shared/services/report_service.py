import json
import urllib.error
import urllib.request
from typing import List
from src.shared.models.types import (
    AnomalyItem,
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

        critical = sum(1 for r in self._reports if r.severity in ("Critical", "High"))
        avg_health = int(sum(r.health_score for r in self._reports) / total)
        yes_count = sum(1 for r in self._reports if r.feedback == "Yes")
        rated_count = sum(1 for r in self._reports if r.feedback is not None)
        fix_rate = int((yes_count / rated_count) * 100) if rated_count else 0

        timeline = [0] * 7
        rule_totals: dict[str, int] = {}
        sev_rows = {"Low": [0] * 6, "Medium": [0] * 6, "High": [0] * 6, "Critical": [0] * 6}
        for idx, rep in enumerate(self._reports):
            if rep.timeline_counts and len(rep.timeline_counts) == 7:
                timeline = [a + b for a, b in zip(timeline, rep.timeline_counts)]
            for rule_name, cnt in rep.rule_counts.items():
                rule_totals[rule_name] = rule_totals.get(rule_name, 0) + cnt
            if rep.severity in sev_rows:
                sev_rows[rep.severity][idx % 6] += 1

        top_errors = sorted(rule_totals.items(), key=lambda x: x[1], reverse=True)[:5] or [("Healthy", 0)]
        heatmap = [sev_rows["Low"], sev_rows["Medium"], sev_rows["High"], sev_rows["Critical"]]

        anomalies_list = [
            AnomalyItem(
                id=f"anom_{idx}",
                pattern=rep.title,
                severity=rep.severity,
                count=sum(rep.rule_counts.values()) or 1,
                first_seen=rep.timestamp,
                anomaly_score=0.0,
            )
            for idx, rep in enumerate(self._reports[:5])
            if rep.severity != "Healthy"
        ]

        return DashboardMetrics(
            health_score=avg_health,
            total_logs_analyzed=total,
            critical_errors=critical,
            anomalies_detected=sum(rule_totals.values()),
            fix_success_rate=fix_rate,
            errors_over_time=timeline,
            time_labels=["T1", "T2", "T3", "T4", "T5", "T6", "T7"],
            top_error_types=top_errors,
            heatmap_matrix=heatmap,
            anomalies=anomalies_list,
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
        cited = "\n".join(report.cited_lines_layer3[:5])
        prompt = (
            f"Incident: {report.title} (Severity: {report.severity})\n"
            f"Root cause: {report.root_cause_layer2}\n"
            f"Evidence:\n{cited}\n\n"
            f"User Question: {question}\n"
            "Answer the user's question concisely based on the incident and evidence:"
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
