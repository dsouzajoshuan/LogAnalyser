import os
import time
import tracemalloc
from src.detection.engine import OpenSSHDetectionEngine
from src.detection.models import DetectionConfig


def benchmark_parse_rate(dataset_path: str) -> float:
    engine = OpenSSHDetectionEngine(DetectionConfig())
    with open(dataset_path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            engine.process_line(line)
    rate = (engine.stats.parsed_lines / max(1, engine.stats.total_lines)) * 100.0
    print(f"[Parse Success] {engine.stats.parsed_lines}/{engine.stats.total_lines} ({rate:.2f}%)")
    return rate


def benchmark_throughput_and_latency(num_lines: int = 100_000) -> tuple[float, float]:
    sample_lines = [
        f"Dec 10 06:55:{i % 60:02d} LabSZ sshd[24200]: Failed password for invalid user admin from 173.234.31.{i % 250 + 1} port 38926 ssh2\n"
        for i in range(1000)
    ]
    engine = OpenSSHDetectionEngine(DetectionConfig())
    t0 = time.perf_counter()
    first_alert_latency = 0.0
    for i in range(num_lines):
        t_line = time.perf_counter()
        alerts = engine.process_line(sample_lines[i % 1000])
        if alerts and first_alert_latency == 0.0:
            first_alert_latency = time.perf_counter() - t_line
    elapsed = time.perf_counter() - t0
    throughput = num_lines / elapsed
    print(f"[Throughput] {throughput:,.0f} lines/sec ({num_lines:,} lines in {elapsed:.2f}s)")
    print(f"[Alert Latency] {first_alert_latency * 1000:.4f} ms")
    return throughput, first_alert_latency


def benchmark_1gb_streaming_memory() -> float:
    line = "Dec 10 06:55:46 LabSZ sshd[24200]: Failed password for invalid user webmaster from 173.234.31.186 port 38926 ssh2\n"
    target_bytes = 1024 * 1024 * 1024  # 1 GB
    total_lines = target_bytes // len(line)
    engine = OpenSSHDetectionEngine(DetectionConfig())

    tracemalloc.start()
    for _ in range(total_lines):
        engine.process_line(line)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    peak_mb = peak / (1024 * 1024)
    print(f"[1 GB Streaming Memory] Peak: {peak_mb:.2f} MB across {total_lines:,} lines")
    return peak_mb


def benchmark_precision_recall() -> tuple[float, float]:
    labelled = []
    # 5 brute-force events from 10.0.0.1 (True Positive: brute_force)
    for i in range(5):
        labelled.append((f"Dec 10 09:00:{i:02d} LabSZ sshd[1]: Failed password for user1 from 10.0.0.1 port 22 ssh2", i == 4))
    # 3 invalid user events from 10.0.0.2 (True Positive: user_enumeration)
    for i, u in enumerate(["u1", "u2", "u3"]):
        labelled.append((f"Dec 10 09:01:{i:02d} LabSZ sshd[2]: Invalid user {u} from 10.0.0.2", i == 2))
    # 2 benign failed logins (True Negative)
    labelled.append(("Dec 10 09:02:00 LabSZ sshd[3]: Failed password for user1 from 10.0.0.3 port 22 ssh2", False))
    labelled.append(("Dec 10 09:02:05 LabSZ sshd[4]: Connection closed by 10.0.0.4 [preauth]", False))

    engine = OpenSSHDetectionEngine(DetectionConfig())
    tp = fp = fn = 0
    for line, expected_alert in labelled:
        emitted = bool(engine.process_line(line))
        if emitted and expected_alert:
            tp += 1
        elif emitted and not expected_alert:
            fp += 1
        elif not emitted and expected_alert:
            fn += 1

    precision = (tp / max(1, tp + fp)) * 100.0
    recall = (tp / max(1, tp + fn)) * 100.0
    print(f"[Precision / Recall] Precision: {precision:.1f}%, Recall: {recall:.1f}%")
    return precision, recall


if __name__ == "__main__":
    dataset_file = os.path.join("dataset", "OpenSSH_2k.log")
    if os.path.exists(dataset_file):
        benchmark_parse_rate(dataset_file)
    benchmark_throughput_and_latency()
    benchmark_precision_recall()
    benchmark_1gb_streaming_memory()
