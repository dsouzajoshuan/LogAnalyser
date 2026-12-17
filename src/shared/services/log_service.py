import re
import time
from typing import Callable, List
from src.shared.models.types import AppContext, FixStep, IncidentReport, PipelineStep


class LogService:
    """Mock log processing & analysis pipeline (redaction, Drain-style clustering, Isolation Forest, Ollama)."""

    SECRET_PATTERNS = [
        (re.compile(r"(password|passwd|pwd|token|secret|api_key)\s*[=:]\s*\S+", re.IGNORECASE), r"\1=[REDACTED]"),
        (re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b"), "[REDACTED_IP]"),
        (re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"), "[REDACTED_EMAIL]"),
    ]

    def redact_secrets(self, raw_text: str) -> str:
        redacted = raw_text
        for pattern, replacement in self.SECRET_PATTERNS:
            redacted = pattern.sub(replacement, redacted)
        return redacted

    def run_analysis_pipeline(
        self,
        raw_logs: str,
        context: AppContext,
        on_step: Callable[[List[PipelineStep]], None],
    ) -> IncidentReport:
        steps = [
            PipelineStep("redact", "Redacting sensitive data (secrets, IPs, emails)", "pending"),
            PipelineStep("parse", "Clustering & deduplicating log templates", "pending"),
            PipelineStep("anomaly", "Running Isolation Forest anomaly detection", "pending"),
            PipelineStep("llm", f"Generating {context.skill_level}-level root cause via Ollama", "pending"),
        ]

        for idx, step in enumerate(steps):
            step.status = "running"
            on_step(list(steps))
            time.sleep(0.45)
            if step.key == "redact":
                _ = self.redact_secrets(raw_logs)
                step.detail = "Masked credentials & IP addresses"
            elif step.key == "parse":
                line_count = max(1, len(raw_logs.strip().splitlines()))
                step.detail = f"Grouped {line_count} lines into 4 templates"
            elif step.key == "anomaly":
                step.detail = "Flagged 2 unusual error spikes"
            elif step.key == "llm":
                step.detail = "Diagnosis & safety-checked fixes ready"
            step.status = "done"
            on_step(list(steps))

        return IncidentReport(
            id="rep_new_01",
            title="Port 22 Bind Failure & Connection Refused",
            app_name=context.app_name or "My Application",
            severity="Critical",
            confidence="High",
            timestamp="Just now",
            health_score=48,
            summary_layer1="Your application failed to start because port 22 is already in use by another process.",
            root_cause_layer2=(
                f"In your {context.tech_stack} setup on {context.hosting}, the service attempted to bind to "
                "port 22, which is already occupied. Subsequent health-check requests failed with ECONNREFUSED."
            ),
            cited_lines_layer3=[
                "Line 14: [ERROR] sshd: Bind to port 22 on 0.0.0.0 failed: Address already in use.",
                "Line 29: [WARN] HealthCheck: Connection refused on [REDACTED_IP]:22",
            ],
            fix_steps=[
                FixStep(1, "Check which process is using port 22", "sudo lsof -i :22"),
                FixStep(
                    2,
                    "Stop the conflicting service or change your app port",
                    "sudo systemctl restart sshd",
                    is_risky=True,
                    warning="Restarting sshd may drop active SSH sessions.",
                ),
            ],
        )
