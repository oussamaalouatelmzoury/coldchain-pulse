from app.core.config import settings
from app.services.llm import models_to_try


def test_fallback_model_is_tried_second(monkeypatch):
    monkeypatch.setattr(settings, "llm_model", "main")
    monkeypatch.setattr(settings, "llm_fallback_model", "backup")
    assert models_to_try() == ["main", "backup"]


def test_no_fallback_or_same_model(monkeypatch):
    monkeypatch.setattr(settings, "llm_model", "main")
    monkeypatch.setattr(settings, "llm_fallback_model", "")
    assert models_to_try() == ["main"]
    monkeypatch.setattr(settings, "llm_fallback_model", "main")
    assert models_to_try() == ["main"]
