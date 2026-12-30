"""Structured JSON logging with secret and sensitive-header redaction."""

from __future__ import annotations

import json
import logging
import re
import sys
from datetime import UTC, datetime
from typing import Any

_SENSITIVE_KEY_NAMES = frozenset(
    {
        "authorization",
        "cookie",
        "set-cookie",
        "token",
        "access_token",
        "refresh_token",
        "github_token",
        "x-github-token",
        "password",
        "secret",
        "client_secret",
        "api_key",
        "x-api-key",
        "database_url",
    }
)

_SECRET_VALUE_PATTERNS = (
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9\-._~+/]+=*"),
    re.compile(r"(?i)://[^:/@\s]+:[^/@\s]+@"),
)


def redact_value(key: str | None, value: Any) -> Any:
    """Redact sensitive keys or token-shaped strings recursively."""
    if key is not None and key.lower() in _SENSITIVE_KEY_NAMES:
        return "[REDACTED]"
    if isinstance(value, dict):
        return {k: redact_value(str(k), v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_value(None, item) for item in value]
    if isinstance(value, str):
        sanitized = value
        for pattern in _SECRET_VALUE_PATTERNS:
            if pattern.pattern.endswith("@"):
                sanitized = pattern.sub("://[REDACTED]@", sanitized)
            else:
                sanitized = pattern.sub("[REDACTED]", sanitized)
        return sanitized
    return value


class JsonLogFormatter(logging.Formatter):
    """Emit structured single-line JSON logs."""

    _RESERVED = frozenset(
        {
            "name",
            "msg",
            "args",
            "levelname",
            "levelno",
            "pathname",
            "filename",
            "module",
            "exc_info",
            "exc_text",
            "stack_info",
            "lineno",
            "funcName",
            "created",
            "msecs",
            "relativeCreated",
            "thread",
            "threadName",
            "processName",
            "process",
            "message",
            "taskName",
        }
    )

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_value(None, record.getMessage()),
        }
        for key, value in record.__dict__.items():
            if key not in self._RESERVED and not key.startswith("_"):
                payload[key] = redact_value(key, value)
        if record.exc_info:
            payload["exception"] = redact_value(None, self.formatException(record.exc_info))
        return json.dumps(payload, default=str)


def configure_logging(log_level: str = "INFO") -> None:
    """Configure root logger for structured JSON output and quiet noisy third-party loggers."""
    level = getattr(logging, log_level.upper(), logging.INFO)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonLogFormatter())

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)

    # Prevent httpx from logging full headers/URLs at DEBUG level unexpectedly.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
