import os
import re
from typing import Tuple

IP_PATTERN = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
SECRET_PATTERN = re.compile(r"(password|passwd|pwd|token|secret|api_key)\s*[=:]\s*\S+", re.IGNORECASE)
WHITESPACE_PATTERN = re.compile(r"\s+")


def clean_log_file(input_path: str, output_path: str) -> Tuple[int, int]:
    """Clean raw log lines by normalizing whitespace, redacting IPs/secrets, and deduplicating."""
    with open(input_path, "r", encoding="utf-8", errors="replace") as fh:
        raw_lines = fh.readlines()

    seen = set()
    cleaned_lines = []
    for line in raw_lines:
        stripped = WHITESPACE_PATTERN.sub(" ", line.strip())
        if not stripped:
            continue
        redacted = SECRET_PATTERN.sub(r"\1=[REDACTED]", stripped)
        redacted = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", redacted)
        redacted = IP_PATTERN.sub("[REDACTED_IP]", redacted)
        if redacted not in seen:
            seen.add(redacted)
            cleaned_lines.append(redacted)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(cleaned_lines) + "\n")

    return len(raw_lines), len(cleaned_lines)


if __name__ == "__main__":
    in_file = os.path.join("dataset", "OpenSSH_2k.log")
    out_file = os.path.join("dataset", "OpenSSH_2k_cleaned.log")
    total, kept = clean_log_file(in_file, out_file)
    print(f"Cleaned {in_file} -> {out_file}: {total} raw lines -> {kept} unique cleaned lines.")
