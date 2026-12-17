from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class User:
    id: str
    name: str
    email: str
    role: str = "Developer"
    avatar_initials: str = "JD"


@dataclass
class AppContext:
    app_name: str
    tech_stack: str
    hosting: str
    skill_level: str  # "Beginner", "Developer", "Expert"
    environment: str = "Production"


@dataclass
class PipelineStep:
    key: str
    label: str
    status: str  # "pending", "running", "done", "error"
    detail: str = ""


@dataclass
class FixStep:
    step_number: int
    title: str
    command_or_action: str
    is_risky: bool = False
    warning: str = ""


@dataclass
class IncidentReport:
    id: str
    title: str
    app_name: str
    severity: str  # "Critical", "Warning", "Healthy"
    confidence: str  # "High", "Medium", "Low"
    timestamp: str
    health_score: int
    summary_layer1: str
    root_cause_layer2: str
    cited_lines_layer3: List[str] = field(default_factory=list)
    fix_steps: List[FixStep] = field(default_factory=list)
    feedback: Optional[str] = None  # "Yes", "No", "Partly", None
    rule_counts: Dict[str, int] = field(default_factory=dict)
    timeline_counts: List[int] = field(default_factory=list)


@dataclass
class AnomalyItem:
    id: str
    pattern: str
    severity: str
    count: int
    first_seen: str
    anomaly_score: float


@dataclass
class DashboardMetrics:
    health_score: int
    total_logs_analyzed: int
    critical_errors: int
    anomalies_detected: int
    fix_success_rate: int
    errors_over_time: List[int]
    time_labels: List[str]
    top_error_types: List[tuple]
    heatmap_matrix: List[List[int]]
    anomalies: List[AnomalyItem]
    recent_incidents: List[IncidentReport]


@dataclass
class ChatMessage:
    sender: str  # "user" or "assistant"
    text: str
    timestamp: str
    cited_lines: List[str] = field(default_factory=list)


@dataclass
class UserPreferences:
    theme: str = "dark"
    default_skill_level: str = "Developer"
    auto_redact_secrets: bool = True
    ollama_model: str = "llama3.2"
    monthly_activity: List[int] = field(default_factory=lambda: [0, 0, 0, 0, 0, 0])
    monthly_labels: List[str] = field(default_factory=lambda: ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
