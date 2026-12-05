"""CLI behavior, using a fake summarizer so no API key is required."""

import io
from pathlib import Path

from grok_ja_summarizer.cli import build_parser, main
from grok_ja_summarizer.errors import ApiError


def test_help_lists_the_options(capsys):
    assert main(["--help"]) == 0
    out = capsys.readouterr().out
    for flag in (
        "--length",
        "--lang",
        "--model",
        "--effort",
        "--output",
        "--timeout",
        "--base-url",
        "--max-chars",
    ):
        assert flag in out
    flat = " ".join(out.split())
    assert "default: medium" in flat
    assert "default: ja" in flat
    assert "default: grok-4.7" in flat
    assert "default: low" in flat
    assert "default: 120" in flat
    assert "120.0" not in flat
    assert "default: https://api.x.ai/v1" in flat
    assert "default: 100000" in flat


def test_version(capsys):
    assert main(["--version"]) == 0
    assert "0.1.0" in capsys.readouterr().out


def test_unknown_length_is_a_usage_error(capsys):
    assert main(["--length", "huge", "note.txt"]) == 2
    assert "invalid choice" in capsys.readouterr().err


def test_file_input_forwards_options(tmp_path: Path, monkeypatch, capsys):
    source = tmp_path / "note.txt"
    source.write_text("本文です。", encoding="utf-8")
    seen = {}

    def fake_summarize(text, **kwargs):
        seen["text"] = text
        seen["kwargs"] = kwargs
        return "要約結果"

    monkeypatch.setattr("grok_ja_summarizer.cli.summarize", fake_summarize)
    code = main(
        [
            str(source),
            "--length",
            "short",
            "--lang",
            "en",
            "--model",
            "grok-4.6",
            "--effort",
            "medium",
            "--timeout",
            "30",
            "--max-chars",
            "500",
        ]
    )
    captured = capsys.readouterr()
    assert code == 0
    assert captured.out.strip() == "要約結果"
    assert seen["text"] == "本文です。"
    assert seen["kwargs"]["length"] == "short"
    assert seen["kwargs"]["language"] == "en"
    assert seen["kwargs"]["model"] == "grok-4.6"
    assert seen["kwargs"]["effort"] == "medium"
    assert seen["kwargs"]["timeout"] == 30.0
    assert seen["kwargs"]["max_chars"] == 500


def test_output_file_and_stdin(tmp_path: Path, monkeypatch, capsys):
    monkeypatch.setattr("grok_ja_summarizer.cli.summarize", lambda text, **kwargs: "stdin-summary")
    monkeypatch.setattr("sys.stdin", io.StringIO("標準入力の本文"))
    destination = tmp_path / "out" / "summary.txt"
    destination.parent.mkdir()
    code = main(["-", "--output", str(destination)])
    assert code == 0
    assert destination.read_text(encoding="utf-8") == "stdin-summary\n"
    assert capsys.readouterr().out == ""


def test_truncation_warning(tmp_path: Path, monkeypatch, capsys):
    source = tmp_path / "long.txt"
    source.write_text("あいうえお", encoding="utf-8")
    monkeypatch.setattr("grok_ja_summarizer.cli.summarize", lambda text, **kwargs: "ok")
    code = main([str(source), "--max-chars", "3"])
    captured = capsys.readouterr()
    assert code == 0
    assert "truncated to 3 characters" in captured.err
    assert captured.out.strip() == "ok"


def test_empty_file_exits_2(tmp_path: Path, capsys):
    source = tmp_path / "empty.txt"
    source.write_text("  \n", encoding="utf-8")
    assert main([str(source)]) == 2
    assert "empty" in capsys.readouterr().err


def test_missing_key_exits_2(tmp_path: Path, monkeypatch, capsys):
    source = tmp_path / "note.txt"
    source.write_text("本文", encoding="utf-8")
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    assert main([str(source)]) == 2
    err = capsys.readouterr().err
    assert "XAI_API_KEY" in err


def test_api_error_exits_1(tmp_path: Path, monkeypatch, capsys):
    source = tmp_path / "note.txt"
    source.write_text("本文", encoding="utf-8")

    def fail(text, **kwargs):
        raise ApiError("xAI API request failed: 401")

    monkeypatch.setattr("grok_ja_summarizer.cli.summarize", fail)
    assert main([str(source)]) == 1
    assert "401" in capsys.readouterr().err


def test_tty_without_input_exits_2(monkeypatch, capsys):
    class Tty(io.StringIO):
        def isatty(self) -> bool:
            return True

    monkeypatch.setattr("sys.stdin", Tty())
    assert main([]) == 2
    assert "No input" in capsys.readouterr().err


def test_epilog_examples_match_the_parser():
    parser = build_parser()
    examples = [
        line.strip()
        for line in parser.epilog.splitlines()
        if "grok-ja-summarize" in line
    ]
    assert examples
    for line in examples:
        command = line.split("|")[-1].strip()
        argv = command.split()[1:]
        parser.parse_args(argv)
