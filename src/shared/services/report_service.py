import json
import os
from typing import List
from src.shared.models.types import (
    AnomalyItem,
    ChatMessage,
    DashboardMetrics,
    FixStep,
    IncidentReport,
)


class ReportService:
    """Mock report, dashboard, JSONL feedback, and AI chat service."""

    def __init__(self, feedback_path: str = "feedback.jsonl") -> None:
        self.feedback_path = feedback_path
        self._reports = self._build_mock_reports()

    def _build_mock_reports(self) -> List[IncidentReport]:
        return [
            IncidentReport(
                id="rep_101",
                title="PostgreSQL Connection Pool Exhausted",
                app_name="Billing API",
                severity="Critical",
                confidence="High",
                timestamp="2026-12-17 14:20",
                health_score=42,
                summary_layer1="The database ran out of available connections, causing API requests to time out.",
                root_cause_layer2="Unclosed database sessions in the /invoice endpoint filled the max_connections=100 pool.",
                cited_lines_layer3=[
                    "Line 412: FATAL: remaining connection slots are reserved for non-replication superuser",
                    "Line 418: TimeoutError: QueuePool limit of size 10 overflow 20 reached",
                ],
                fix_steps=[
                    FixStep(1, "Inspect active idle connections", "SELECT count(*) FROM pg_stat_activity WHERE state = 'idle';"),
                    FixStep(
                        2,
                        "Terminate stuck idle connections",
                        "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'idle';",
                        is_risky=True,
                        warning="Terminating backends will abort any in-flight queries on those connections.",
                    ),
                ],
                feedback="Yes",
            ),
            IncidentReport(
                id="rep_102",
                title="Nginx 502 Bad Gateway on Upstream",
                app_name="Storefront Web",
                severity="Warning",
                confidence="Medium",
                timestamp="2026-12-16 09:45",
                health_score=68,
                summary_layer1="Nginx could not reach the backend Node/Python worker on port 8000.",
                root_cause_layer2="The upstream worker restarted after hitting its memory limit, causing a 12-second outage.",
                cited_lines_layer3=[
                    "Line 88: [error] connect() failed (111: Connection refused) while connecting to upstream",
                ],
                fix_steps=[
                    FixStep(1, "Verify upstream worker status", "systemctl status app-worker"),
                    FixStep(2, "Increase worker memory limit or add swap", "free -h"),
                ],
                feedback=None,
            ),
            IncidentReport(
                id="rep_103",
                title="Routine Auth Audit & Token Refresh",
                app_name="Auth Gateway",
                severity="Healthy",
                confidence="High",
                timestamp="2026-12-15 18:10",
                health_score=94,
                summary_layer1="No critical errors found; only routine token refresh warnings.",
                root_cause_layer2="Two expired refresh tokens were rejected normally by the auth middleware.",
                cited_lines_layer3=["Line 19: [INFO] Token expired for user [REDACTED_EMAIL], prompting re-login."],
                fix_steps=[FixStep(1, "No action required", "Monitor normally.")],
                feedback="Yes",
            ),
        ]

    def get_dashboard_metrics(self) -> DashboardMetrics:
        return DashboardMetrics(
            health_score=74,
            total_logs_analyzed=1284,
            critical_errors=14,
            anomalies_detected=5,
            fix_success_rate=88,
            errors_over_time=[4, 7, 3, 12, 9, 5, 2],
            time_labels=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
            top_error_types=[("DB Pool", 14), ("502 Gateway", 9), ("Port Bind", 6), ("Auth Timeout", 4)],
            heatmap_matrix=[
                [1, 0, 2, 4, 1, 0],
                [0, 3, 5, 2, 1, 0],
                [2, 1, 0, 6, 3, 1],
                [0, 0, 1, 2, 4, 2],
            ],
            anomalies=[
                AnomalyItem("anom_1", "QueuePool limit reached", "Critical", 14, "14:20", -0.82),
                AnomalyItem("anom_2", "connect() failed 111", "Warning", 9, "09:45", -0.64),
                AnomalyItem("anom_3", "sshd bind port 22 failed", "Critical", 6, "08:12", -0.79),
            ],
            recent_incidents=list(self._reports),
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

    def ask_ai_chat(self, report: IncidentReport, question: str) -> ChatMessage:
        return ChatMessage(
            sender="assistant",
            text=(
                f"Based on '{report.title}' ({report.confidence} confidence), the root cause is: "
                f"{report.root_cause_layer2} Start with Step 1: `{report.fix_steps[0].command_or_action}`."
            ),
            timestamp="Just now",
            cited_lines=report.cited_lines_layer3[:1],
        )
