import json
import os
import pickle
from typing import Any, Dict, Optional
import urllib.error
import urllib.request
from src.detection.models import SecurityAlert
from src.shared.services.train_model import extract_features

EXPLANATION_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "explanation": {"type": "string"},
    },
    "required": ["explanation"],
    "additionalProperties": False,
}


class RiskClassifier:
    """Computes IsolationForest anomaly_score for sorting and optional Ollama explanations without altering rule severity."""

    def __init__(
        self,
        model_path: str = os.path.join("models", "isolation_forest.pkl"),
        use_ollama: bool = False,
        ollama_model: str = "llama3.2",
        ollama_url: str = "http://localhost:11434/api/generate",
    ) -> None:
        self.use_ollama = use_ollama
        self.ollama_model = ollama_model
        self.ollama_url = ollama_url
        self._if_bundle: Optional[dict] = None
        if os.path.exists(model_path):
            with open(model_path, "rb") as fh:
                self._if_bundle = pickle.load(fh)

    def _isolation_forest_score(self, alert: SecurityAlert) -> float:
        if self._if_bundle is None or not alert.evidence_lines:
            return 0.0
        feats = extract_features(alert.evidence_lines, self._if_bundle["templates"])
        raw = float(self._if_bundle["model"].decision_function(feats).min())
        return round(max(0.0, min(100.0, (0.25 - raw) * 100.0)), 2)

    def _ask_ollama_explanation(self, alert: SecurityAlert) -> Optional[str]:
        prompt = (
            "Explain this OpenSSH security alert in 1-2 plain English sentences for a non-expert. "
            "Do not change or mention severity.\n"
            f"Rule: {alert.rule_id} | IP: {alert.source_ip} | User: {alert.username}\n"
            f"Summary: {alert.explanation}"
        )
        payload = {
            "model": self.ollama_model,
            "prompt": prompt,
            "format": EXPLANATION_SCHEMA,
            "stream": False,
        }
        try:
            req = urllib.request.Request(
                self.ollama_url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            parsed = json.loads(body.get("response", "{}"))
            text = parsed.get("explanation", "").strip()
            if text:
                return text
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            pass
        return None

    def classify(self, alert: SecurityAlert) -> SecurityAlert:
        # Severity is strictly determined by rules; anomaly_score is only for sorting within a severity level.
        alert.anomaly_score = self._isolation_forest_score(alert)
        if self.use_ollama:
            llm_explanation = self._ask_ollama_explanation(alert)
            if llm_explanation:
                alert.explanation = llm_explanation
        return alert
