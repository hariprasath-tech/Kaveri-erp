"""
Conversation Context Manager for Hey Dragon AI Assistant.
Maintains an isolated, 6-turn sliding window conversation history per user session,
backed by Redis with in-memory fallback.
"""

import json
import logging
import os
from typing import Any

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger("assistant.context")

# Max 6 conversational turns = 12 messages (user + assistant)
MAX_HISTORY_MESSAGES = 12
DEFAULT_TTL_SECONDS = 1800  # 30 minutes


class ConversationContextManager:
    """
    Manages conversational session context with Redis storage and sliding-window expiry.
    """

    _redis_client = None
    _in_memory_fallback: dict[str, tuple[list[dict[str, Any]], float]] = {}

    @classmethod
    def _get_redis(cls):
        if cls._redis_client is not None:
            return cls._redis_client
        redis_url = os.environ.get("REDIS_URL") or getattr(settings, "REDIS_URL", None)
        if redis_url:
            try:
                import redis

                client = redis.from_url(redis_url, decode_responses=True)
                client.ping()
                cls._redis_client = client
                return cls._redis_client
            except Exception as e:
                logger.warning("Redis connection failed for assistant context, using fallback: %s", e)
                cls._redis_client = False
                return None
        return None

    @classmethod
    def _make_key(cls, user_id: Any, session_id: str | None = None) -> str:
        s_id = session_id or "default"
        u_id = user_id if user_id is not None else "anon"
        return f"kaveri:assistant:ctx:{u_id}:{s_id}"

    @classmethod
    def get_history(cls, user_id: Any, session_id: str | None = None) -> list[dict[str, Any]]:
        """Retrieves conversational history for the user session."""
        key = cls._make_key(user_id, session_id)
        r = cls._get_redis()

        if r:
            try:
                raw = r.get(key)
                if raw:
                    return json.loads(raw)
                return []
            except Exception as e:
                logger.error("Redis get error: %s", e)

        # Fallback to in-memory store
        entry = cls._in_memory_fallback.get(key)
        if entry:
            messages, expiry_ts = entry
            if timezone.now().timestamp() < expiry_ts:
                return list(messages)
            else:
                del cls._in_memory_fallback[key]
        return []

    @classmethod
    def append_message(
        cls,
        user_id: Any,
        session_id: str | None,
        role: str,
        text: str,
    ) -> list[dict[str, Any]]:
        """
        Appends a message to the session context, maintaining the 6-turn (12-message) sliding window.
        Refreshes TTL to 30 minutes.
        """
        history = cls.get_history(user_id, session_id)
        history.append(
            {
                "role": role,
                "text": text,
                "timestamp": timezone.now().isoformat(),
            }
        )

        # Enforce sliding window (keep only last MAX_HISTORY_MESSAGES)
        if len(history) > MAX_HISTORY_MESSAGES:
            history = history[-MAX_HISTORY_MESSAGES:]

        key = cls._make_key(user_id, session_id)
        r = cls._get_redis()

        if r:
            try:
                r.setex(key, DEFAULT_TTL_SECONDS, json.dumps(history))
                return history
            except Exception as e:
                logger.error("Redis setex error: %s", e)

        # In-memory fallback
        expiry_ts = timezone.now().timestamp() + DEFAULT_TTL_SECONDS
        cls._in_memory_fallback[key] = (history, expiry_ts)
        return history

    @classmethod
    def clear_history(cls, user_id: Any, session_id: str | None = None) -> None:
        """Clears conversational history for the specified user session."""
        key = cls._make_key(user_id, session_id)
        r = cls._get_redis()
        if r:
            try:
                r.delete(key)
            except Exception as e:
                logger.error("Redis delete error: %s", e)

        if key in cls._in_memory_fallback:
            del cls._in_memory_fallback[key]
