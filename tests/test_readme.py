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
