"""Call the xAI Responses API and return a summary."""

from __future__ import annotations

import os
from typing import Any

from grok_ja_summarizer.errors import ApiError, MissingApiKeyError
from grok_ja_summarizer.prompts import (
    Language,
    Length,
    clip_text,
    coerce_language,
    coerce_length,
    system_prompt,
    user_content,
)

# Flagship text model. See https://docs.x.ai/docs/models
DEFAULT_MODEL = "grok-4.7"
DEFAULT_BASE_URL = "https://api.x.ai/v1"
# Summaries are one-shot. Low effort stays faster than the model's high default.
DEFAULT_EFFORT = "low"
DEFAULT_TIMEOUT = 120
MAX_INPUT_CHARS = 100_000
EFFORTS = ("low", "medium", "high", "xhigh")


def summarize(
    text: str,
    *,
    length: Length | str = Length.MEDIUM,
    language: Language | str = Language.JA,
    model: str = DEFAULT_MODEL,
    effort: str = DEFAULT_EFFORT,
    client: Any | None = None,
    api_key: str | None = None,
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = DEFAULT_TIMEOUT,
    max_chars: int = MAX_INPUT_CHARS,
) -> str:
    """Summarize `text` with Grok and return the summary string.

    The API key is read from `api_key` or the `XAI_API_KEY` environment
    variable. Pass `client` (an object with `responses.create`) to skip client
    construction, which is how tests avoid a real key and network call.

    Requests use the OpenAI-compatible Responses API at `base_url` and set
    `store` to false so the source text is not kept for later continuation.
    """
    chosen_length = coerce_length(length)
    chosen_language = coerce_language(language)
    chosen_model = _require_non_empty(model, "model")
    chosen_effort = _require_effort(effort)
    if timeout <= 0:
        raise ValueError("timeout must be greater than zero")

    clipped, truncated = clip_text(text, max_chars)
    api_client = client if client is not None else build_client(
        api_key=api_key,
        base_url=base_url,
        timeout=timeout,
    )
    try:
        response = api_client.responses.create(
            model=chosen_model,
            input=[
                {"role": "system", "content": system_prompt(chosen_length, chosen_language)},
                {
                    "role": "user",
                    "content": user_content(clipped, truncated=truncated, max_chars=max_chars),
                },
            ],
            reasoning={"effort": chosen_effort},
            store=False,
        )
    except Exception as exc:
        raise ApiError(f"xAI API request failed: {exc}") from exc

    summary = extract_output_text(response)
    if not summary:
        raise ApiError("xAI API returned an empty summary.")
    return summary


def build_client(*, api_key: str | None, base_url: str, timeout: float) -> Any:
    """Build an OpenAI SDK client pointed at the xAI API."""
    key = api_key if api_key is not None else os.environ.get("XAI_API_KEY")
    if key is None or not key.strip():
        raise MissingApiKeyError(
            "Set the XAI_API_KEY environment variable to your xAI API key "
            "(https://console.x.ai)."
        )
    try:
        from openai import OpenAI
    except ImportError as exc:  # pragma: no cover - dependency is installed with the package
        raise ApiError(
            "The openai package is required. Reinstall grok-ja-summarizer with pip."
        ) from exc
    return OpenAI(api_key=key.strip(), base_url=base_url, timeout=timeout)


def extract_output_text(response: Any) -> str:
    """Read summary text from a Responses API result."""
    direct = getattr(response, "output_text", None)
    if isinstance(direct, str) and direct.strip():
        return direct.strip()

    output = getattr(response, "output", None)
    if not isinstance(output, (list, tuple)):
        return ""

    chunks: list[str] = []
    for item in output:
        if getattr(item, "type", None) != "message":
            continue
        for part in getattr(item, "content", None) or []:
            if getattr(part, "type", None) == "output_text":
                part_text = getattr(part, "text", "")
                if isinstance(part_text, str) and part_text:
                    chunks.append(part_text)
    return "\n".join(chunks).strip()


def _require_non_empty(value: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must not be empty")
    return value.strip()


def _require_effort(value: str) -> str:
    if value not in EFFORTS:
        allowed = ", ".join(EFFORTS)
        raise ValueError(f"effort must be one of: {allowed}")
    return value
