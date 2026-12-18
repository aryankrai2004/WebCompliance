from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from app.privacy.redaction.redactor import redact_text


class RedactingFilter(logging.Filter):
    """Scrubs potential secrets, tokens, and PHI/PII from all log messages."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_text(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    redact_text(arg) if isinstance(arg, str) else arg for arg in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    k: redact_text(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
        return True


def configure_logging(logs_dir: Path, level: int = logging.INFO) -> logging.Logger:
    """Configure local-only rotating file and console logging with redaction."""
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / "webcompliance.log"

    root_logger = logging.getLogger("webcompliance")
    root_logger.setLevel(level)
    root_logger.propagate = False

    if not root_logger.handlers:
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        redactor = RedactingFilter()

        file_handler = RotatingFileHandler(
            log_file, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        file_handler.addFilter(redactor)

        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        stream_handler.addFilter(redactor)

        root_logger.addHandler(file_handler)
        root_logger.addHandler(stream_handler)

    return root_logger
