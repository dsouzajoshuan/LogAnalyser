import os
import re
from typing import Tuple

ALLOWED_EXTENSIONS = {".log", ".json", ".txt", ".gz"}
MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB


def validate_log_file(file_path: str) -> Tuple[bool, str]:
    if not file_path or not os.path.exists(file_path):
        return False, "File does not exist."
    _, ext = os.path.splitext(file_path.lower())
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"Unsupported file type '{ext or 'none'}'. Allowed: .log, .json, .txt, .gz."
    size = os.path.getsize(file_path)
    if size == 0:
        return False, "File is empty."
    if size > MAX_FILE_SIZE_BYTES:
        return False, "File exceeds the 50 MB limit."
    return True, ""


def validate_email(email: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()))
