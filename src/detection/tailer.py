import os
import time
from typing import Optional
from src.detection.engine import OpenSSHDetectionEngine


class LogTailer:
    """Streams an OpenSSH log file line-by-line and handles log rotation/truncation."""

    def __init__(self, file_path: str, engine: OpenSSHDetectionEngine, poll_interval: float = 0.2) -> None:
        self.file_path = file_path
        self.engine = engine
        self.poll_interval = poll_interval
        self._offset: int = 0
        self._inode: Optional[int] = None

    def process_existing(self) -> None:
        """Read from the start of the file once (useful for batch/benchmark runs)."""
        if not os.path.exists(self.file_path):
            return
        stat = os.stat(self.file_path)
        self._inode = stat.st_ino
        with open(self.file_path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                self.engine.process_line(line)
            self._offset = fh.tell()

    def poll_once(self) -> int:
        """Read any newly appended lines, resetting offset if the file was rotated or truncated."""
        if not os.path.exists(self.file_path):
            return 0
        stat = os.stat(self.file_path)
        if self._inode is not None and (stat.st_ino != self._inode or stat.st_size < self._offset):
            self._offset = 0
        self._inode = stat.st_ino

        lines_read = 0
        with open(self.file_path, "r", encoding="utf-8", errors="replace") as fh:
            fh.seek(self._offset)
            while True:
                line = fh.readline()
                if not line or not line.endswith("\n"):
                    break
                self.engine.process_line(line)
                lines_read += 1
                self._offset = fh.tell()
        return lines_read

    def tail_forever(self, stop_flag: Optional[list] = None) -> None:
        while not (stop_flag and stop_flag[0]):
            if self.poll_once() == 0:
                time.sleep(self.poll_interval)
