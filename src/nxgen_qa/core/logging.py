"""Structured logging configuration with Rich console and rotating file handlers."""

import logging
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler

LOGGER_NAME = "nxgen_qa"
_SECRET_PATTERN = re.compile(
    r"(?i)(api[_-]?key|token|secret|password|passwd)\s*([:=])\s*([^\s,;]+)"
)


def redact_sensitive(text: str) -> str:
    """Mask secret-like key/value pairs before writing log output."""
    return _SECRET_PATTERN.sub(r"\1\2[REDACTED]", text)


class _RedactingFilter(logging.Filter):
    """Logging filter that redacts credential-like patterns from messages."""

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        redacted = redact_sensitive(msg)
        if redacted != msg:
            record.msg = redacted
            record.args = ()
        return True


def configure_logging(
    level: str = "INFO",
    *,
    log_file: Path | None = None,
    max_bytes: int = 5_242_880,
    backup_count: int = 3,
    json_mode: bool = False,
    quiet: bool = False,
) -> logging.Logger:
    """Configure and return the toolkit root logger.

    In ``json_mode``, console logs are routed to stderr and restricted to WARNING+
    so stdout always remains clean, parseable JSON.
    """
    logger = logging.getLogger(LOGGER_NAME)
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(numeric_level)
    logger.propagate = False

    # Close and clear existing handlers to avoid duplicate output across calls.
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)

    redacting_filter = _RedactingFilter()

    if not quiet:
        console = Console(stderr=True)
        console_handler = RichHandler(
            console=console,
            show_time=False,
            show_path=False,
            markup=False,
            rich_tracebacks=False,
        )
        console_handler.setLevel(logging.WARNING if json_mode else numeric_level)
        console_handler.addFilter(redacting_filter)
        logger.addHandler(console_handler)

    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8",
        )
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")
        )
        file_handler.addFilter(redacting_filter)
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a child logger under the ``nxgen_qa`` namespace."""
    if not name or name == LOGGER_NAME:
        return logging.getLogger(LOGGER_NAME)
    return logging.getLogger(f"{LOGGER_NAME}.{name}")
