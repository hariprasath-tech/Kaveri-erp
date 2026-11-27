# Regression tests for B0 security hardening
import importlib

import pytest
from django.core.exceptions import ImproperlyConfigured


# Ensure that when SECRET_KEY env var is missing, settings raise ImproperlyConfigured
def test_missing_secret_key(monkeypatch):
    monkeypatch.setattr("dotenv.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.delenv("SECRET_KEY", raising=False)
    from config import settings

    try:
        with pytest.raises(ImproperlyConfigured):
            importlib.reload(settings)
    finally:
        # Restore environment and reload settings cleanly
        monkeypatch.undo()
        importlib.reload(settings)


# Ensure DEMO_MODE defaults to False when not set
def test_demo_mode_default(monkeypatch):
    monkeypatch.setattr("dotenv.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.delenv("DEMO_MODE", raising=False)
    from config import settings

    try:
        importlib.reload(settings)
        assert settings.DEMO_MODE is False
    finally:
        # Restore environment and reload settings cleanly
        monkeypatch.undo()
        importlib.reload(settings)
