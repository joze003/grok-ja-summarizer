"""The API client is called with the documented request shape."""

from types import SimpleNamespace

import pytest

from grok_ja_summarizer.errors import ApiError, MissingApiKeyError
from grok_ja_summarizer.summarize import (
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    extract_output_text,
    summarize,
)


def _client(text: str = "要約です。"):
    response = SimpleNamespace(output_text=text, output=[])
    calls = {}

    class Responses:
        def create(self, **kwargs):
            calls["kwargs"] = kwargs
            return response

    return SimpleNamespace(responses=Responses()), calls


def test_summarize_uses_responses_api_defaults():
    client, calls = _client("  要約です。 \n")
    result = summarize("これはテストです。", client=client)

    assert result == "要約です。"
    kwargs = calls["kwargs"]
    assert set(kwargs) == {"model", "input", "reasoning", "store"}
    assert kwargs["model"] == DEFAULT_MODEL
    assert kwargs["store"] is False
    assert kwargs["reasoning"] == {"effort": "low"}
    assert [message["role"] for message in kwargs["input"]] == ["system", "user"]
    assert "これはテストです。" in kwargs["input"][1]["content"]
    assert "Write the summary in Japanese" in kwargs["input"][0]["content"]
    assert "XAI" not in str(kwargs)


def test_summarize_forwards_length_language_model_and_effort():
    client, calls = _client("Summary.")
    summarize(
        "本文",
        length="bullets",
        language="en",
        model=" grok-4.6 ",
        effort="high",
        client=client,
    )
    kwargs = calls["kwargs"]
    assert kwargs["model"] == "grok-4.6"
    assert kwargs["reasoning"] == {"effort": "high"}
    system = kwargs["input"][0]["content"]
    assert "4 to 7 bullet points" in system
    assert "Write the summary in English" in system


def test_truncated_source_is_noted_in_the_user_message():
    client, calls = _client("短い要約")
    summarize("あいうえおかきくけこ", client=client, max_chars=4)
    user = calls["kwargs"]["input"][1]["content"]
    assert "あいうえ" in user
    assert "おか" not in user
    assert "truncated to the first 4 characters" in user


def test_injected_client_does_not_need_an_api_key(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    client, _calls = _client("ok")
    assert summarize("本文", client=client) == "ok"


def test_missing_api_key(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    with pytest.raises(MissingApiKeyError, match="XAI_API_KEY"):
        summarize("本文")


def test_blank_api_key_is_rejected(monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", "   ")
    with pytest.raises(MissingApiKeyError):
        summarize("本文")


def test_api_errors_are_wrapped_without_echoing_the_key():
    class Responses:
        def create(self, **kwargs):
            raise RuntimeError("connection reset")

    secret = "xai-secret-value"
    with pytest.raises(ApiError, match="connection reset") as exc_info:
        summarize("本文", client=SimpleNamespace(responses=Responses()), api_key=secret)
    assert secret not in str(exc_info.value)


def test_empty_summary_raises():
    client, _calls = _client("  \n")
    with pytest.raises(ApiError, match="empty summary"):
        summarize("本文", client=client)


def test_extracts_text_from_output_items_when_output_text_is_empty():
    part = SimpleNamespace(type="output_text", text="箇条書きです。")
    message = SimpleNamespace(type="message", content=[part])
    reasoning = SimpleNamespace(type="reasoning", content=[])
    response = SimpleNamespace(output_text="", output=[reasoning, message])
    assert extract_output_text(response) == "箇条書きです。"


def test_rejects_bad_options():
    client, _calls = _client()
    with pytest.raises(ValueError, match="effort"):
        summarize("本文", client=client, effort="none")
    with pytest.raises(ValueError, match="model"):
        summarize("本文", client=client, model=" ")
    with pytest.raises(ValueError, match="timeout"):
        summarize("本文", client=client, timeout=0)


def test_default_base_url_is_the_xai_endpoint():
    assert DEFAULT_BASE_URL == "https://api.x.ai/v1"
    assert DEFAULT_MODEL == "grok-4.7"
