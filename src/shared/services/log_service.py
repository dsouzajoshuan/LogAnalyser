import json
import os
import re
import urllib.error
import urllib.request
import uuid
from typing import Callable, Dict, List
from src.detection.engine import OpenSSHDetectionEngine
from src.detection.models import DetectionConfig, SecurityAlert
from src.shared.models.types import AppContext, FixStep, IncidentReport, PipelineStep

SEVERITY_RANK: Dict[str, int] = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1, "Healthy": 0}


class LogService:
    """Log processing pipeline: secret redaction, OpenSSHDetectionEngine rules + IsolationForest ranking, and Ollama."""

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
            PipelineStep("parse", "Parsing & deduplicating authentication events", "pending"),
            PipelineStep("anomaly", "Running rule-based detection & IsolationForest ranking", "pending"),
            PipelineStep("llm", f"Generating {context.skill_level}-level explanation via Ollama", "pending"),
        ]

        raw_lines = [ln.strip() for ln in raw_logs.splitlines() if ln.strip()]

        # 1. Redact (for safe display/LLM)
        steps[0].status = "running"
        on_step(list(steps))
        redacted_lines = [self.redact_secrets(ln) for ln in raw_lines]
        steps[0].detail = f"Processed {len(raw_lines)} lines"
        steps[0].status = "done"
        on_step(list(steps))

        # 2. Parse & deduplicate stats
        steps[1].status = "running"
        on_step(list(steps))
        unique_redacted = list(dict.fromkeys(redacted_lines))
        steps[1].detail = f"{len(unique_redacted)} unique lines"
        steps[1].status = "done"
        on_step(list(steps))

        # 3. Rule-based detection + IsolationForest ranking
        steps[2].status = "running"
        on_step(list(steps))
        cfg = DetectionConfig.from_file(os.path.join("src", "detection", "config.json"))
        engine = OpenSSHDetectionEngine(cfg)
        alerts: List[SecurityAlert] = []
        for ln in raw_lines:
            alerts.extend(engine.process_line(ln))

        alerts.sort(key=lambda a: (SEVERITY_RANK.get(a.severity, 0), a.anomaly_score), reverse=True)
        steps[2].detail = f"{len(alerts)} alerts ({engine.stats.parsed_lines}/{engine.stats.total_lines} parsed)"
        steps[2].status = "done"
        on_step(list(steps))

        # 4. Ollama explanation
        steps[3].status = "running"
        on_step(list(steps))
        top_alert = alerts[0] if alerts else None
        fallback_summary = (
            top_alert.explanation
            if top_alert
            else "No security threats detected; only routine authentication activity."
        )
        sample = "\n".join(
            [self.redact_secrets(ln) for ln in (top_alert.evidence_lines if top_alert else unique_redacted[:5])]
        )
        prompt = (
            f"App: {context.app_name or 'SSH Host'} | Stack: {context.tech_stack or 'OpenSSH'} | "
            f"Level: {context.skill_level}\nSummary: {fallback_summary}\nEvidence:\n{sample}\n\n"
            "Explain the root cause in 2 plain-English sentences."
        )
        try:
            req = urllib.request.Request(
                "http://localhost:11434/api/generate",
                data=json.dumps({"model": "llama3.2", "prompt": prompt, "stream": False}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                explanation = json.loads(resp.read().decode("utf-8")).get("response", "").strip() or fallback_summary
        except (urllib.error.URLError, TimeoutError, OSError):
            explanation = fallback_summary
        steps[3].detail = "Analysis complete"
        steps[3].status = "done"
        on_step(list(steps))

        severity = top_alert.severity if top_alert else "Healthy"
        score_penalty = sum({"Critical": 45, "High": 25, "Medium": 12, "Low": 4}.get(a.severity, 0) for a in alerts[:3])
        health_score = max(10, 100 - score_penalty)
        title = (
            f"{top_alert.rule_id.replace('_', ' ').title()} ({top_alert.source_ip})"
            if top_alert
            else f"{context.app_name or 'OpenSSH'} — Healthy"
        )
        cited = [self.redact_secrets(ln) for ln in (top_alert.evidence_lines if top_alert else unique_redacted[:3])]
        fix_steps = (
            [FixStep(i + 1, a.rule_id.replace("_", " ").title(), a.fix) for i, a in enumerate(alerts[:3])]
            if alerts
            else [FixStep(1, "No action required", "No suspicious activity detected.")]
        )

        rule_counts: Dict[str, int] = {}
        for a in alerts:
            label = a.rule_id.replace("_", " ").title()
            rule_counts[label] = rule_counts.get(label, 0) + 1

        # Bucket alerts/failures into 7 slices across the log for the timeline chart
        timeline_counts = [0] * 7
        if raw_lines:
            bucket_size = max(1, len(raw_lines) // 7)
            for idx, ln in enumerate(raw_lines):
                if "Failed" in ln or "Invalid user" in ln:
                    b = min(6, idx // bucket_size)
                    timeline_counts[b] += 1

        return IncidentReport(
            id=f"rep_{uuid.uuid4().hex[:8]}",
            title=title,
            app_name=context.app_name or "OpenSSH",
            severity=severity,
            confidence="High" if alerts else "Medium",
            timestamp="Just now",
            health_score=health_score,
            summary_layer1=fallback_summary,
            root_cause_layer2=explanation,
            cited_lines_layer3=cited,
            fix_steps=fix_steps,
            rule_counts=rule_counts,
            timeline_counts=timeline_counts,
        )
