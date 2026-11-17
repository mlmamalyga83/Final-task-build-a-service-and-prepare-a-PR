import json
from unittest.mock import patch

import httpx
import pytest

from config.settings import settings
from llm.client import LLMError, _close_client, call_llm
from services.cache import TTLCache
from services.summarizer import FALLBACK_RESPONSE, Summarizer


class DummyCache:
    def __init__(self):
        self._store = {}

    def get(self, text: str) -> str | None:
        return self._store.get(text)

    def set(self, text: str, value: str) -> None:
        self._store[text] = value


def test_summarizer_success():
    with patch("services.summarizer.call_llm", return_value="Краткий пересказ текста."):
        s = Summarizer()
        result = s.process("Какой-то длинный текст для проверки.")
        assert result["summary"] == "Краткий пересказ текста."
        assert result["cached"] is False
        assert result["model"] != "fallback"


def test_summarizer_fallback():
    with patch("services.summarizer.call_llm", side_effect=LLMError("test error")):
        s = Summarizer()
        result = s.process("Какой-то текст.")
        assert result["summary"] == FALLBACK_RESPONSE
        assert result["model"] == "fallback"
        assert result["cached"] is False


def test_summarizer_cache_hit():
    dummy = DummyCache()
    dummy._store["Какой-то текст."] = "Закешированный ответ."
    with patch("services.summarizer.call_llm", return_value="Новый ответ."):
        s = Summarizer(cache=dummy)
        result = s.process("Какой-то текст.")
        assert result["summary"] == "Закешированный ответ."
        assert result["cached"] is True


def test_summarizer_cache_miss():
    dummy = DummyCache()
    with patch("services.summarizer.call_llm", return_value="Новый ответ."):
        s = Summarizer(cache=dummy)
        result = s.process("Новый текст.")
        assert result["summary"] == "Новый ответ."
        assert result["cached"] is False
        assert dummy._store.get("Новый текст.") == "Новый ответ."


def test_cache_ttl():
    cache = TTLCache(ttl=0)
    cache.set("text", "value")
    import time
    time.sleep(0.01)
    assert cache.get("text") is None


def test_cache_key_includes_model():
    cache = TTLCache()
    old_model = settings.llm_model
    settings.llm_model = "model-a"
    cache.set("some text", "result-a")
    settings.llm_model = "model-b"
    result = cache.get("some text")
    settings.llm_model = old_model
    assert result is None, "Cache key should depend on model name"


def test_cache_maxsize_eviction():
    cache = TTLCache(ttl=3600, maxsize=2)
    cache.set("a", "1")
    cache.set("b", "2")
    cache.set("c", "3")
    assert cache.get("a") is None
    assert cache.get("b") is not None or cache.get("c") is not None


def test_fallback_not_cached():
    dummy = DummyCache()
    with patch("services.summarizer.call_llm", side_effect=LLMError("error")):
        s = Summarizer(cache=dummy)
        s.process("text")
    assert dummy._store.get("text") is None


def test_invalid_json_from_llm():
    with patch("services.summarizer.call_llm", side_effect=LLMError("Invalid JSON response from LLM")):
        s = Summarizer()
        result = s.process("text")
        assert result["model"] == "fallback"


def test_llm_client_invalid_json():
    _close_client()
    with patch("llm.client._get_client") as mock_get:
        mock_client = mock_get.return_value
        mock_client.post.return_value.raise_for_status.return_value = None
        mock_client.post.return_value.json.side_effect = json.JSONDecodeError("bad json", "", 0)
        with pytest.raises(LLMError, match="Invalid JSON"):
            call_llm([{"role": "user", "content": "hi"}])


def test_llm_client_empty_content():
    _close_client()
    with patch("llm.client._get_client") as mock_get:
        mock_client = mock_get.return_value
        mock_client.post.return_value.raise_for_status.return_value = None
        mock_client.post.return_value.json.return_value = {
            "choices": [{"message": {"content": ""}}]
        }
        with pytest.raises(LLMError, match="empty content"):
            call_llm([{"role": "user", "content": "hi"}])


def test_llm_client_missing_field():
    _close_client()
    with patch("llm.client._get_client") as mock_get:
        mock_client = mock_get.return_value
        mock_client.post.return_value.raise_for_status.return_value = None
        mock_client.post.return_value.json.return_value = {"unexpected": "response"}
        with pytest.raises(LLMError, match="Unexpected.*format"):
            call_llm([{"role": "user", "content": "hi"}])


def test_llm_client_retry_then_fail():
    _close_client()
    with patch("llm.client._get_client") as mock_get:
        mock_client = mock_get.return_value
        mock_client.post.side_effect = httpx.TimeoutException("timeout", request=None)
        with pytest.raises(LLMError, match="failed after 3 attempts"):
            call_llm([{"role": "user", "content": "hi"}])