from dataclasses import dataclass, field
import json
import os
from typing import List


@dataclass
class DetectionConfig:
    brute_force_threshold: int = 5
    brute_force_window_sec: int = 60
    brute_force_severity: str = "High"
    user_enum_threshold: int = 3
    user_enum_window_sec: int = 60
    user_enum_severity: str = "Medium"
    break_in_failures_threshold: int = 5
    break_in_window_sec: int = 600
    break_in_severity: str = "Critical"
    root_login_severity: str = "High"
    distributed_ip_threshold: int = 10
    distributed_window_sec: int = 300
    distributed_severity: str = "High"
    new_source_severity: str = "Low"
    alert_group_window_sec: int = 300
    idle_ip_ttl_sec: int = 900
    max_evidence_lines: int = 5
    supabase_batch_size: int = 50
    supabase_flush_interval_sec: float = 1.0
    use_ollama_risk_classifier: bool = False
    ollama_model: str = "llama3.2"

    @classmethod
    def from_file(cls, path: str) -> "DetectionConfig":
        if not os.path.exists(path):
            return cls()
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        return cls(
            brute_force_threshold=raw["brute_force"]["threshold"],
            brute_force_window_sec=raw["brute_force"]["window_sec"],
            brute_force_severity=raw["brute_force"]["severity"],
            user_enum_threshold=raw["user_enumeration"]["threshold"],
            user_enum_window_sec=raw["user_enumeration"]["window_sec"],
            user_enum_severity=raw["user_enumeration"]["severity"],
            break_in_failures_threshold=raw["successful_break_in"]["failures_threshold"],
            break_in_window_sec=raw["successful_break_in"]["window_sec"],
            break_in_severity=raw["successful_break_in"]["severity"],
            root_login_severity=raw["root_login"]["severity"],
            distributed_ip_threshold=raw["distributed_attack"]["ip_threshold"],
            distributed_window_sec=raw["distributed_attack"]["window_sec"],
            distributed_severity=raw["distributed_attack"]["severity"],
            new_source_severity=raw["new_source"]["severity"],
            alert_group_window_sec=raw.get("alert_group_window_sec", 300),
            idle_ip_ttl_sec=raw.get("idle_ip_ttl_sec", 900),
            max_evidence_lines=raw.get("max_evidence_lines", 5),
            supabase_batch_size=raw.get("supabase_batch_size", 50),
            supabase_flush_interval_sec=raw.get("supabase_flush_interval_sec", 1.0),
            use_ollama_risk_classifier=raw.get("use_ollama_risk_classifier", False),
            ollama_model=raw.get("ollama_model", "llama3.2"),
        )


@dataclass(slots=True)
class ParsedAuthEvent:
    timestamp: float
    event_type: str  # "failed_password", "invalid_user", "accepted", "other"
    username: str
    source_ip: str
    raw_line: str
    is_invalid_user: bool = False


@dataclass
class SecurityAlert:
    rule_id: str
    severity: str
    source_ip: str
    username: str
    explanation: str
    fix: str
    evidence_lines: List[str] = field(default_factory=list)
    occurrence_count: int = 1
    anomaly_score: float = 0.0
    timestamp: float = 0.0

    def to_record(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "severity": self.severity,
            "source_ip": self.source_ip,
            "username": self.username,
            "explanation": self.explanation,
            "fix": self.fix,
            "evidence_lines": self.evidence_lines,
            "occurrence_count": self.occurrence_count,
            "anomaly_score": self.anomaly_score,
        }


@dataclass
class EngineStats:
    total_lines: int = 0
    parsed_lines: int = 0
    skipped_lines: int = 0
    alerts_emitted: int = 0
    alerts_suppressed: int = 0
