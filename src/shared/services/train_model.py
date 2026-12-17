import csv
import os
import pickle
import re
from typing import List, Tuple
import numpy as np
from sklearn.ensemble import IsolationForest

ERROR_RE = re.compile(r"\b(error|fatal|failed|break-in)\b", re.IGNORECASE)
AUTH_RE = re.compile(r"\b(invalid|authentication failure|disconnect)\b", re.IGNORECASE)


def load_templates(csv_path: str) -> List[Tuple[str, re.Pattern]]:
    templates: List[Tuple[str, re.Pattern]] = []
    with open(csv_path, "r", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            escaped = re.escape(row["EventTemplate"]).replace(r"\<\*\>", ".*?")
            templates.append((row["EventId"], re.compile(escaped)))
    return templates


def extract_features(lines: List[str], templates: List[Tuple[str, re.Pattern]]) -> np.ndarray:
    rows = []
    for line in lines:
        template_idx = 0
        for idx, (_, pattern) in enumerate(templates, start=1):
            if pattern.search(line):
                template_idx = idx
                break
        rows.append([
            template_idx,
            len(line),
            1 if ERROR_RE.search(line) else 0,
            1 if AUTH_RE.search(line) else 0,
        ])
    return np.asarray(rows, dtype=np.float32)


def train_isolation_forest(
    log_path: str,
    templates_path: str,
    model_output_path: str,
) -> Tuple[int, int]:
    """Train an IsolationForest model on parsed OpenSSH log features and save it."""
    with open(log_path, "r", encoding="utf-8", errors="replace") as fh:
        lines = [line.strip() for line in fh if line.strip()]

    templates = load_templates(templates_path)
    features = extract_features(lines, templates)

    model = IsolationForest(contamination=0.05, random_state=42, n_jobs=-1)
    preds = model.fit_predict(features)
    anomaly_count = int(np.sum(preds == -1))

    os.makedirs(os.path.dirname(model_output_path), exist_ok=True)
    with open(model_output_path, "wb") as fh:
        pickle.dump({"model": model, "templates": templates}, fh)

    return len(lines), anomaly_count


if __name__ == "__main__":
    cleaned = os.path.join("dataset", "OpenSSH_2k_cleaned.log")
    raw = os.path.join("dataset", "OpenSSH_2k.log")
    log_file = cleaned if os.path.exists(cleaned) else raw
    templates_file = os.path.join("dataset", "OpenSSH_2k.log_templates.csv")
    out_model = os.path.join("models", "isolation_forest.pkl")

    total, anomalies = train_isolation_forest(log_file, templates_file, out_model)
    print(f"Trained IsolationForest on {total} lines from {log_file}. Flagged {anomalies} anomalies -> {out_model}")
