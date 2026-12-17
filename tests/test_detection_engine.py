import os
import tempfile
import unittest
from src.detection.engine import OpenSSHDetectionEngine
from src.detection.models import DetectionConfig
from src.detection.storage import AlertBatchWriter
from src.detection.tailer import LogTailer


class TestOpenSSHDetectionEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = OpenSSHDetectionEngine(DetectionConfig())

    def test_rule1_brute_force(self) -> None:
        alerts = []
        for i in range(5):
            line = f"Dec 10 06:55:{10 + i:02d} LabSZ sshd[100]: Failed password for admin from 10.0.0.5 port 22 ssh2"
            alerts.extend(self.engine.process_line(line))
        self.assertTrue(any(a.rule_id == "brute_force" and a.severity == "High" for a in alerts))

    def test_rule2_user_enumeration(self) -> None:
        alerts = []
        for idx, user in enumerate(["alice", "bob", "charlie"]):
            line = f"Dec 10 06:56:{10 + idx:02d} LabSZ sshd[101]: Invalid user {user} from 10.0.0.9"
            alerts.extend(self.engine.process_line(line))
        self.assertTrue(any(a.rule_id == "user_enumeration" and a.severity == "Medium" for a in alerts))

    def test_rule3_successful_break_in(self) -> None:
        for i in range(5):
            self.engine.process_line(
                f"Dec 10 06:57:{10 + i:02d} LabSZ sshd[102]: Failed password for deploy from 10.0.0.12 port 22 ssh2"
            )
        alerts = self.engine.process_line(
            "Dec 10 07:00:00 LabSZ sshd[102]: Accepted password for deploy from 10.0.0.12 port 22 ssh2"
        )
        self.assertTrue(any(a.rule_id == "successful_break_in" and a.severity == "Critical" for a in alerts))

    def test_rule3_order_matters_success_then_failures_not_critical(self) -> None:
        a1 = self.engine.process_line(
            "Dec 10 07:00:00 LabSZ sshd[102]: Accepted password for deploy from 10.0.0.13 port 22 ssh2"
        )
        self.assertFalse(any(a.rule_id == "successful_break_in" for a in a1))
        for i in range(5):
            a_fail = self.engine.process_line(
                f"Dec 10 07:01:{10 + i:02d} LabSZ sshd[102]: Failed password for deploy from 10.0.0.13 port 22 ssh2"
            )
            self.assertFalse(any(a.rule_id == "successful_break_in" for a in a_fail))

    def test_rule4_root_login(self) -> None:
        alerts = self.engine.process_line(
            "Dec 10 07:01:00 LabSZ sshd[103]: Accepted publickey for root from 192.168.1.20 port 22 ssh2"
        )
        self.assertTrue(any(a.rule_id == "root_login" and a.severity == "High" for a in alerts))

    def test_rule5_distributed_attack(self) -> None:
        alerts = []
        for i in range(10):
            line = f"Dec 10 07:02:{10 + i:02d} LabSZ sshd[104]: Failed password for appuser from 172.16.0.{i + 1} port 22 ssh2"
            alerts.extend(self.engine.process_line(line))
        self.assertTrue(any(a.rule_id == "distributed_attack" and a.severity == "High" for a in alerts))

    def test_rule6_new_source(self) -> None:
        a1 = self.engine.process_line(
            "Dec 10 07:03:00 LabSZ sshd[105]: Accepted password for joshua from 192.168.1.50 port 22 ssh2"
        )
        a2 = self.engine.process_line(
            "Dec 10 07:04:00 LabSZ sshd[105]: Accepted password for joshua from 192.168.1.50 port 22 ssh2"
        )
        a3 = self.engine.process_line(
            "Dec 10 07:05:00 LabSZ sshd[105]: Accepted password for joshua from 192.168.1.99 port 22 ssh2"
        )
        self.assertTrue(any(a.rule_id == "new_source" and a.severity == "Low" for a in a1))
        self.assertFalse(any(a.rule_id == "new_source" for a in a2))
        self.assertTrue(any(a.rule_id == "new_source" for a in a3))

    def test_alert_grouping_suppresses_repeats_for_5_minutes(self) -> None:
        emitted = []
        for i in range(8):
            emitted.extend(
                self.engine.process_line(
                    f"Dec 10 07:10:{10 + i:02d} LabSZ sshd[106]: Failed password for admin from 10.1.1.1 port 22 ssh2"
                )
            )
        brute_alerts = [a for a in emitted if a.rule_id == "brute_force"]
        self.assertEqual(len(brute_alerts), 1)
        self.assertGreater(self.engine.stats.alerts_suppressed, 0)

    def test_unparseable_lines_skipped_and_counted(self) -> None:
        alerts = self.engine.process_line("CORRUPTED GARBAGE LINE WITHOUT SYSLOG HEADER")
        self.assertEqual(alerts, [])
        self.assertEqual(self.engine.stats.skipped_lines, 1)

    def test_idle_ip_eviction(self) -> None:
        self.engine.process_line("Dec 10 06:00:00 LabSZ sshd[107]: Failed password for admin from 10.9.9.9 port 22 ssh2")
        self.assertIn("10.9.9.9", self.engine._ip_last_seen)
        self.engine.process_line("Dec 10 07:00:00 LabSZ sshd[108]: Failed password for admin from 10.9.9.8 port 22 ssh2")
        self.assertNotIn("10.9.9.9", self.engine._ip_last_seen)

    def test_log_rotation_and_offline_queue(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = os.path.join(tmp, "auth.log")
            offline_path = os.path.join(tmp, "offline.jsonl")
            writer = AlertBatchWriter(supabase_client=None, offline_path=offline_path, batch_size=1, flush_interval_sec=0.05)
            engine = OpenSSHDetectionEngine(DetectionConfig(), on_alert=writer.enqueue)
            tailer = LogTailer(log_path, engine)

            try:
                with open(log_path, "w", encoding="utf-8") as fh:
                    fh.write("Dec 10 08:00:00 LabSZ sshd[200]: Accepted password for root from 10.0.0.2 port 22 ssh2\n")
                    fh.write("Dec 10 08:00:01 LabSZ sshd[200]: Connection closed by 10.0.0.2 [preauth]\n")
                self.assertEqual(tailer.poll_once(), 2)

                # Simulate log truncation/rotation (smaller size triggers offset reset)
                with open(log_path, "w", encoding="utf-8") as fh:
                    fh.write("Dec 10 08:01:00 LabSZ sshd[201]: Accepted password for root from 10.0.0.3 port 22 ssh2\n")
                self.assertEqual(tailer.poll_once(), 1)
            finally:
                writer.flush_and_stop()
            self.assertTrue(os.path.exists(offline_path))


if __name__ == "__main__":
    unittest.main()
