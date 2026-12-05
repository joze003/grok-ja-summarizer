"""README examples have to parse as real CLI invocations."""

import shlex
from pathlib import Path

from grok_ja_summarizer.cli import build_parser

README = Path(__file__).resolve().parents[1] / "README.md"


def _commands(readme: str) -> list[list[str]]:
    commands: list[list[str]] = []
    for block in _bash_blocks(readme):
        for raw_line in block.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            argv = _command_argv(line)
            if argv is not None:
                commands.append(argv)
    return commands


def _bash_blocks(readme: str) -> list[str]:
    blocks: list[str] = []
    lines = readme.splitlines()
    index = 0
    while index < len(lines):
        if lines[index].startswith("```bash"):
            index += 1
            collected: list[str] = []
            while index < len(lines) and not lines[index].startswith("```"):
                collected.append(lines[index])
                index += 1
            blocks.append("\n".join(collected))
        index += 1
    return blocks


def _command_argv(line: str) -> list[str] | None:
    try:
        tokens = shlex.split(line)
    except ValueError:
        return None
    if "grok-ja-summarize" not in tokens:
        return None
    start = tokens.index("grok-ja-summarize")
    return tokens[start + 1 :]


def test_readme_usage_matches_the_cli():
    readme = README.read_text(encoding="utf-8")
    commands = _commands(readme)
    assert len(commands) >= 8
    parser = build_parser()
    for argv in commands:
        parser.parse_args(argv)


def test_readme_shows_badges_sample_and_labeled_example():
    readme = README.read_text(encoding="utf-8")
    sample = (README.parent / "examples" / "sample.txt").read_text(encoding="utf-8").strip()
    assert sample in readme
    assert "actions/workflows/ci.yml/badge.svg" in readme
    assert "github/license/joze003/grok-ja-summarizer" in readme
    assert "python-3.10" in readme
    assert "これは API の実行結果ではありません" in readme
    assert "This is not output from the API" in readme


def test_package_metadata_is_filled_in():
    text = (README.parent / "pyproject.toml").read_text(encoding="utf-8")
    assert 'description = "Summarize Japanese text with xAI\'s Grok API"' in text
    assert "keywords" in text
    assert "classifiers" in text
    assert "Natural Language :: Japanese" in text
    assert 'Homepage = "https://github.com/joze003/grok-ja-summarizer"' in text
    assert 'Repository = "https://github.com/joze003/grok-ja-summarizer"' in text
