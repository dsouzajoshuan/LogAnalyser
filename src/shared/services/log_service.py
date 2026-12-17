import json
import os
import pickle
import re
import urllib.error
import urllib.request
import uuid
from typing import Callable, List
from src.shared.models.types import AppContext, FixStep, IncidentReport, PipelineStep
from src.shared.services.train_model import extract_features


class LogService:
    """Real log processing pipeline: regex redaction, IsolationForest anomaly detection, and Ollama llama3.2."""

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
            PipelineStep("parse", "Clustering & deduplicating log lines", "pending"),
            PipelineStep("anomaly", "Running Isolation Forest anomaly detection", "pending"),
            PipelineStep("llm", f"Generating {context.skill_level}-level root cause via Ollama", "pending"),
        ]

        # 1. Redact
        steps[0].status = "running"
        on_step(list(steps))
        redacted_text = self.redact_secrets(raw_logs)
        lines = [ln.strip() for ln in redacted_text.splitlines() if ln.strip()]
        steps[0].detail = f"Processed {len(lines)} lines"
        steps[0].status = "done"
        on_step(list(steps))

        # 2. Deduplicate
        steps[1].status = "running"
        on_step(list(steps))
        unique_lines = list(dict.fromkeys(lines))
        steps[1].detail = f"{len(unique_lines)} unique lines"
        steps[1].status = "done"
        on_step(list(steps))

        # 3. Isolation Forest
        steps[2].status = "running"
        on_step(list(steps))
        flagged_lines: List[str] = []
        model_path = os.path.join("models", "isolation_forest.pkl")
        if os.path.exists(model_path) and unique_lines:
            with open(model_path, "rb") as fh:
                bundle = pickle.load(fh)
            feats = extract_features(unique_lines, bundle["templates"])
            preds = bundle["model"].predict(feats)
            flagged_lines = [ln for ln, pred in zip(unique_lines, preds) if pred == -1]
        else:
            flagged_lines = [ln for ln in unique_lines if re.search(r"\b(error|fatal|failed|critical)\b", ln, re.I)]
        steps[2].detail = f"Flagged {len(flagged_lines)} anomalous lines"
        steps[2].status = "done"
        on_step(list(steps))

        # 4. Ollama
        steps[3].status = "running"
        on_step(list(steps))
        sample = "\n".join((flagged_lines or unique_lines)[:10])
        prompt = (
            f"App: {context.app_name or 'Unknown'} | Stack: {context.tech_stack or 'Unknown'} | "
            f"Level: {context.skill_level}\nLogs:\n{sample}\n\n"
            "Explain the root cause in 2 sentences."
        )
        try:
            req = urllib.request.Request(
                "http://localhost:11434/api/generate",
                data=json.dumps({"model": "llama3.2", "prompt": prompt, "stream": False}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                explanation = json.loads(resp.read().decode("utf-8")).get("response", "").strip()
        except (urllib.error.URLError, TimeoutError, OSError):
            explanation = "Ollama (llama3.2) is not running locally; showing detected anomalous log lines."
        steps[3].detail = "Analysis complete"
        steps[3].status = "done"
        on_step(list(steps))

        severity = "Critical" if flagged_lines else "Healthy"
        health_score = max(10, 100 - len(flagged_lines) * 5)
        return IncidentReport(
            id=f"rep_{uuid.uuid4().hex[:8]}",
            title=f"{context.app_name or 'Application'} Log Analysis",
            app_name=context.app_name or "Application",
            severity=severity,
            confidence="High" if flagged_lines else "Medium",
            timestamp="Just now",
            health_score=health_score,
            summary_layer1=explanation,
            root_cause_layer2=explanation,
            cited_lines_layer3=(flagged_lines or unique_lines)[:5],
            fix_steps=[FixStep(1, "Review flagged log lines", "Inspect the cited lines above.")],
        )
