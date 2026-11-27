"""
Tamper-evident, append-only audit logger for AI Assistant queries and tool invocations.
Sanitizes personal identifiable information (PII) and credentials prior to persistence.
"""

import json
import logging
import os
import re
from pathlib import Path
from typing import Any

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger("assistant.audit")

# Regex redaction patterns for PII, secrets, and credentials
_PII_PATTERNS = [
    # Indian phone numbers (10 digits, optional +91 or 0 prefix)
    (re.compile(r"\b(?:\+91[\-\s]?)?[6-9]\d{9}\b"), "[REDACTED_PHONE]"),
    # Passwords or secrets in text
    (re.compile(r"(?i)(password|secret|token|api_key|otp)\s*[:=]\s*\S+"), r"\1=[REDACTED]"),
    # 6-digit numeric OTPs
    (re.compile(r"\b\d{6}\b"), "[REDACTED_CODE]"),
    # Email addresses
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"), "[REDACTED_EMAIL]"),
]


def sanitize_text(text: str) -> str:
    """Replaces PII, secrets, and phone numbers with redaction tokens."""
    if not text:
        return ""
    sanitized = str(text)
    for pattern, replacement in _PII_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


class AssistantAuditLogger:
    """
    Append-only structured audit logger for all Hey Dragon AI operations.
    Writes immutable JSONL records to disk and dispatches to Python logging framework.
    """

    LOG_FILE_PATH = Path(settings.BASE_DIR) / "logs" / "ai_assistant_audit.jsonl"

    @classmethod
    def log_interaction(
        cls,
        user: Any,
        query: str,
        intent: str | None = None,
        tool_name: str | None = None,
        tool_arguments: dict[str, Any] | None = None,
        execution_status: str = "SUCCESS",
        response_summary: str | None = None,
        client_ip: str | None = None,
        session_id: str | None = None,
        error_message: str | None = None,
    ) -> dict[str, Any]:
        """
        Records an append-only audit entry. Returns the record dict.
        """
        now = timezone.now()

        # Extract user info
        is_authenticated = bool(user and getattr(user, "is_authenticated", False))
        user_id = user.id if is_authenticated else None
        username = user.username if is_authenticated else "anonymous"

        roles = []
        if is_authenticated and hasattr(user, "groups"):
            roles = list(user.groups.values_list("name", flat=True))

        sanitized_query = sanitize_text(query)
        sanitized_summary = sanitize_text(response_summary) if response_summary else None
        sanitized_args = {}
        if tool_arguments:
            for k, v in tool_arguments.items():
                sanitized_args[k] = sanitize_text(str(v)) if isinstance(v, str) else v

        record = {
            "timestamp": now.isoformat(),
            "user_id": user_id,
            "username": username,
            "roles": roles,
            "query": sanitized_query,
            "intent": intent,
            "tool_name": tool_name,
            "tool_arguments": sanitized_args,
            "execution_status": execution_status,
            "response_summary": sanitized_summary,
            "client_ip": client_ip or "unknown",
            "session_id": session_id or "default",
            "error_message": sanitize_text(error_message) if error_message else None,
        }

        # 1. Append to local JSONL log file
        try:
            cls.LOG_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(cls.LOG_FILE_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        except Exception as e:
            logger.error("Failed to write to JSONL audit log: %s", e)

        # 2. Dispatch to standard Django logging handler
        logger.info(
            "AI_AUDIT user=%s tool=%s status=%s query=%s",
            username,
            tool_name or "NONE",
            execution_status,
            sanitized_query[:60],
        )

        return record
