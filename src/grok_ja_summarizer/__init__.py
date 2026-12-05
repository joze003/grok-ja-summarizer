"""Summarize Japanese text with xAI's Grok API."""

from grok_ja_summarizer.errors import (
    ApiError,
    EmptyInputError,
    MissingApiKeyError,
    SourceError,
    SummarizerError,
)
from grok_ja_summarizer.prompts import Language, Length
from grok_ja_summarizer.summarize import (
    DEFAULT_BASE_URL,
    DEFAULT_EFFORT,
    DEFAULT_MODEL,
    DEFAULT_TIMEOUT,
    MAX_INPUT_CHARS,
    summarize,
)

__version__ = "0.1.0"

__all__ = [
    "DEFAULT_BASE_URL",
    "DEFAULT_EFFORT",
    "DEFAULT_MODEL",
    "DEFAULT_TIMEOUT",
    "MAX_INPUT_CHARS",
    "ApiError",
    "EmptyInputError",
    "Language",
    "Length",
    "MissingApiKeyError",
    "SourceError",
    "SummarizerError",
    "summarize",
    "__version__",
]
