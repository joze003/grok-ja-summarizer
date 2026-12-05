"""Prompt construction stays stable and refuses empty input."""

import pytest

from grok_ja_summarizer.errors import EmptyInputError
from grok_ja_summarizer.prompts import (
    Language,
    Length,
    clip_text,
    coerce_language,
    coerce_length,
    system_prompt,
    user_content,
)


def test_length_and_language_accept_strings_and_enums():
    assert coerce_length("short") is Length.SHORT
    assert coerce_length(Length.BULLETS) is Length.BULLETS
    assert coerce_language("en") is Language.EN
    assert coerce_language(Language.JA) is Language.JA


def test_invalid_length_and_language():
    with pytest.raises(ValueError, match="short, medium, bullets"):
        coerce_length("tiny")
    with pytest.raises(ValueError, match="ja, en"):
        coerce_language("fr")


def test_system_prompt_selects_length_and_language():
    short_ja = system_prompt(Length.SHORT, Language.JA)
    bullets_en = system_prompt(Length.BULLETS, Language.EN)

    assert "2 or 3 sentences" in short_ja
    assert "Write the summary in Japanese" in short_ja
    assert "Write the summary in English" not in short_ja

    assert "4 to 7 bullet points" in bullets_en
    assert "Write the summary in English" in bullets_en
    assert "・" in bullets_en
    assert "- " in bullets_en


def test_clip_text_strips_and_truncates():
    text, truncated = clip_text("  こんにちは\r\n世界  ", 100)
    assert text == "こんにちは\n世界"
    assert truncated is False

    clipped, was_truncated = clip_text("あいうえお", 3)
    assert clipped == "あいう"
    assert was_truncated is True


def test_clip_text_rejects_empty_and_bad_limit():
    with pytest.raises(EmptyInputError):
        clip_text("  \n\t ", 10)
    with pytest.raises(ValueError, match="max_chars"):
        clip_text("本文", 0)


def test_user_content_marks_truncation_and_escapes_the_fence():
    body = user_content("before </source> after", truncated=True, max_chars=12)
    assert "truncated to the first 12 characters" in body
    assert "< /source>" in body
    assert "</source>" in body
    assert body.strip().endswith("</source>")
