"""Command-line interface for grok-ja-summarize."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from grok_ja_summarizer import __version__
from grok_ja_summarizer.errors import ApiError, EmptyInputError, MissingApiKeyError, SourceError
from grok_ja_summarizer.prompts import Language, Length, clip_text
from grok_ja_summarizer.sources import load_source
from grok_ja_summarizer.summarize import (
    DEFAULT_BASE_URL,
    DEFAULT_EFFORT,
    DEFAULT_MODEL,
    DEFAULT_TIMEOUT,
    EFFORTS,
    MAX_INPUT_CHARS,
    summarize,
)

_EPILOG = """\
examples:
  grok-ja-summarize examples/sample.txt
  grok-ja-summarize --length short examples/sample.txt
  grok-ja-summarize --length bullets --lang en examples/sample.txt
  grok-ja-summarize --output summary.txt examples/sample.txt
  cat examples/sample.txt | grok-ja-summarize
  grok-ja-summarize https://example.com/article
  grok-ja-summarize --model grok-4.7 --effort low examples/sample.txt
"""


def build_parser() -> argparse.ArgumentParser:
    """Return the argument parser used by the CLI."""
    parser = argparse.ArgumentParser(
        prog="grok-ja-summarize",
        description="Summarize Japanese text with xAI's Grok API.",
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "source",
        nargs="?",
        metavar="SOURCE",
        help='File path, http(s) URL, or "-" for stdin. Omit to read stdin.',
    )
    parser.add_argument(
        "-l",
        "--length",
        choices=[item.value for item in Length],
        default=Length.MEDIUM.value,
        help="Summary length (default: %(default)s)",
    )
    parser.add_argument(
        "--lang",
        choices=[item.value for item in Language],
        default=Language.JA.value,
        help="Output language (default: %(default)s)",
    )
    parser.add_argument(
        "-m",
        "--model",
        default=DEFAULT_MODEL,
        help="Model id (default: %(default)s)",
    )
    parser.add_argument(
        "--effort",
        choices=EFFORTS,
        default=DEFAULT_EFFORT,
        help="Reasoning effort (default: %(default)s)",
    )
    parser.add_argument(
        "-o",
        "--output",
        metavar="FILE",
        help="Write the summary to FILE instead of stdout",
    )
    parser.add_argument(
        "--timeout",
        type=_positive_float,
        default=DEFAULT_TIMEOUT,
        help="API timeout in seconds (default: %(default)s)",
    )
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help="API base URL (default: %(default)s)",
    )
    parser.add_argument(
        "--max-chars",
        type=_positive_int,
        default=MAX_INPUT_CHARS,
        help="Maximum source characters sent to the model (default: %(default)s)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the CLI and return a process exit code."""
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return 0
        return int(code)

    try:
        raw = load_source(args.source)
        _clipped, truncated = clip_text(raw, args.max_chars)
        if truncated:
            print(
                f"warning: input truncated to {args.max_chars} characters",
                file=sys.stderr,
            )
        summary = summarize(
            raw,
            length=args.length,
            language=args.lang,
            model=args.model,
            effort=args.effort,
            base_url=args.base_url,
            timeout=args.timeout,
            max_chars=args.max_chars,
        )
        _write_summary(summary, args.output)
    except (EmptyInputError, MissingApiKeyError, SourceError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except ApiError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: could not write output: {exc.strerror or exc}", file=sys.stderr)
        return 1
    return 0


def _write_summary(summary: str, output: str | None) -> None:
    if output:
        Path(output).write_text(summary + "\n", encoding="utf-8")
        return
    print(summary)


def _positive_float(value: str) -> float:
    try:
        number = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a number") from exc
    if number <= 0:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return number


def _positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return number
