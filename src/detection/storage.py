import json
import os
import queue
import threading
from typing import List, Optional
from src.detection.models import SecurityAlert


class AlertBatchWriter:
    """Off-thread batched Supabase writer with local JSONL queue fallback when offline."""

    def __init__(
        self,
        supabase_client: Optional[object] = None,
        offline_path: str = "offline_alerts.jsonl",
        batch_size: int = 50,
        flush_interval_sec: float = 1.0,
    ) -> None:
        self._client = supabase_client
        self.offline_path = offline_path
        self.batch_size = batch_size
        self.flush_interval_sec = flush_interval_sec
        self._queue: queue.Queue = queue.Queue()
        self._stop_event = threading.Event()
        self._worker = threading.Thread(target=self._run, daemon=True)
        self._worker.start()

    def enqueue(self, alert: SecurityAlert) -> None:
        self._queue.put(alert.to_record())

    def flush_and_stop(self, timeout: float = 5.0) -> None:
        self._stop_event.set()
        self._worker.join(timeout=timeout)

    def _run(self) -> None:
        buffer: List[dict] = []
        while not self._stop_event.is_set() or not self._queue.empty():
            try:
                item = self._queue.get(timeout=self.flush_interval_sec)
                buffer.append(item)
                if len(buffer) >= self.batch_size:
                    self._write_batch(buffer)
                    buffer.clear()
            except queue.Empty:
                if buffer:
                    self._write_batch(buffer)
                    buffer.clear()
        if buffer:
            self._write_batch(buffer)

    def _write_batch(self, batch: List[dict]) -> None:
        if self._client is not None:
            try:
                self._flush_offline_queue()
                self._client.table("security_alerts").insert(batch).execute()
                return
            except Exception:
                pass
        with open(self.offline_path, "a", encoding="utf-8") as fh:
            for record in batch:
                fh.write(json.dumps(record) + "\n")

    def _flush_offline_queue(self) -> None:
        if self._client is None or not os.path.exists(self.offline_path):
            return
        with open(self.offline_path, "r", encoding="utf-8") as fh:
            records = [json.loads(line) for line in fh if line.strip()]
        if records:
            self._client.table("security_alerts").insert(records).execute()
            os.remove(self.offline_path)
