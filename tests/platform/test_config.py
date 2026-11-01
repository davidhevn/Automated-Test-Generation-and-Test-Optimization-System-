from __future__ import annotations

import pytest

from app.config import Settings, get_settings


def test_settings_defaults_are_offline_safe():
    s = Settings(_env_file=None)
    assert s.llm_provider == "mock"
    assert s.gemini_model == "gemini-2.5-flash"
    assert s.gemini_api_key == ""
    assert s.app_version == "0.1.0"


def test_settings_read_environment(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "secret")
    s = Settings(_env_file=None)
    assert s.llm_provider == "gemini"
    assert s.gemini_api_key == "secret"


def test_settings_reject_unknown_provider(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("LLM_PROVIDER", "skynet")
    with pytest.raises(ValueError):
        Settings(_env_file=None)


def test_active_faults_parses_csv(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("FAULTS", " f01, F-05 ,,F20")
    assert Settings(_env_file=None).active_faults == frozenset({"F01", "F05", "F20"})


def test_active_faults_empty_by_default():
    assert Settings(_env_file=None).active_faults == frozenset()


def test_get_settings_is_cached():
    assert get_settings() is get_settings()
