"""Load source text from a file, an http(s) URL, or stdin."""

from __future__ import annotations

import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import TextIO
from urllib.parse import urlparse

from grok_ja_summarizer import __version__
from grok_ja_summarizer.errors import SourceError

# Keep a runaway download or file from being read into memory.
SOURCE_BYTE_LIMIT = 2_000_000
FETCH_TIMEOUT_SECONDS = 20.0
USER_AGENT = (
    f"grok-ja-summarizer/{__version__} (+https://github.com/joze003/grok-ja-summarizer)"
)

_HTML_SUFFIXES = {".html", ".htm"}
_CHARSET_RE = re.compile(r"charset=\s*[\"']?\s*([A-Za-z0-9._-]+)", re.IGNORECASE)
_META_CHARSET_RE = re.compile(br"""charset=["']?\s*([A-Za-z0-9._-]+)""", re.IGNORECASE)
_SKIP_TAGS = {"script", "style", "noscript", "template", "svg"}
_BLOCK_TAGS = {
    "p",
    "div",
    "br",
    "li",
    "tr",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "section",
    "article",
}


def load_source(source: str | None, *, stdin: TextIO | None = None) -> str:
    """Read text from a path, an http(s) URL, or stdin.

    `source` of None or "-" reads stdin. A terminal stdin is rejected so the
    command does not wait forever when the user forgot an argument.
    """
    if source is None or source == "-":
        return _read_stdin(sys.stdin if stdin is None else stdin)
    if _has_url_scheme(source):
        if not _is_http_url(source):
            raise SourceError(f"Only http and https URLs are supported: {source}")
        return fetch_url(source)
    return read_file(source)


def read_file(path: str) -> str:
    """Read a UTF-8 text file. HTML files are reduced to visible text."""
    file_path = Path(path)
    if not file_path.is_file():
        raise SourceError(f"File not found: {path}")
    size = file_path.stat().st_size
    if size > SOURCE_BYTE_LIMIT:
        raise SourceError(f"File exceeds {SOURCE_BYTE_LIMIT} bytes: {path}")
    try:
        text = file_path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise SourceError(f"Could not read {path} as UTF-8.") from exc
    except OSError as exc:
        raise SourceError(f"Could not read {path}: {exc.strerror or exc}") from exc
    if file_path.suffix.lower() in _HTML_SUFFIXES:
        return html_to_text(text)
    return text


def fetch_url(url: str, *, timeout: float = FETCH_TIMEOUT_SECONDS) -> str:
    """Fetch a URL and return plain text. HTML responses are stripped."""
    _require_http_url(url)
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html, text/plain;q=0.9, */*;q=0.1",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            final_url = response.geturl()
            _require_http_url(final_url)
            content_type = response.headers.get("Content-Type", "")
            payload = response.read(SOURCE_BYTE_LIMIT + 1)
    except SourceError:
        raise
    except urllib.error.HTTPError as exc:
        raise SourceError(f"HTTP {exc.code} while fetching {url}") from exc
    except urllib.error.URLError as exc:
        raise SourceError(f"Could not fetch {url}: {exc.reason}") from exc
    except TimeoutError as exc:
        raise SourceError(f"Timed out fetching {url}") from exc
    except OSError as exc:
        raise SourceError(f"Could not fetch {url}: {exc}") from exc

    if len(payload) > SOURCE_BYTE_LIMIT:
        raise SourceError(f"Response from {url} exceeds {SOURCE_BYTE_LIMIT} bytes.")

    text = decode_bytes(payload, content_type)
    if _should_extract_html(text, content_type):
        return html_to_text(text)
    return text


def html_to_text(html: str) -> str:
    """Drop scripts, styles, and tags. Keep the title when the body omits it."""
    parser = _HTMLTextExtractor()
    parser.feed(html)
    parser.close()
    body = _collapse_whitespace("".join(parser.chunks))
    title = _collapse_whitespace("".join(parser.title_parts))
    if title and title not in body:
        return f"{title}\n\n{body}".strip()
    return body.strip()


def decode_bytes(data: bytes, content_type: str) -> str:
    """Decode a response body using the header, a meta charset, then UTF-8."""
    declared = _charset_from_content_type(content_type)
    meta = _charset_from_html_bytes(data)
    for charset in (declared, meta, "utf-8", "cp932"):
        if not charset:
            continue
        try:
            return data.decode(charset)
        except (LookupError, UnicodeDecodeError):
            continue
    return data.decode("utf-8", errors="replace")


def _read_stdin(stream: TextIO) -> str:
    if stream.isatty():
        raise SourceError("No input. Pass a file, a URL, or pipe text on stdin.")
    buffer = getattr(stream, "buffer", None)
    if buffer is None:
        text = stream.read(SOURCE_BYTE_LIMIT + 1)
        if len(text.encode("utf-8")) > SOURCE_BYTE_LIMIT:
            raise SourceError(f"Input exceeds {SOURCE_BYTE_LIMIT} bytes.")
        return text
    payload = buffer.read(SOURCE_BYTE_LIMIT + 1)
    if len(payload) > SOURCE_BYTE_LIMIT:
        raise SourceError(f"Input exceeds {SOURCE_BYTE_LIMIT} bytes.")
    try:
        return payload.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise SourceError("Standard input is not valid UTF-8.") from exc


def _has_url_scheme(value: str) -> bool:
    """True for explicit URLs. A Windows drive letter is not a scheme."""
    parsed = urlparse(value)
    return bool(parsed.scheme) and len(parsed.scheme) > 1 and "://" in value


def _is_http_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme.lower() in {"http", "https"} and bool(parsed.netloc)


def _require_http_url(url: str) -> None:
    if not _is_http_url(url):
        raise SourceError(f"Only http and https URLs are supported: {url}")


def _charset_from_content_type(content_type: str) -> str | None:
    match = _CHARSET_RE.search(content_type)
    return match.group(1) if match else None


def _charset_from_html_bytes(data: bytes) -> str | None:
    match = _META_CHARSET_RE.search(data[:4096])
    if not match:
        return None
    return match.group(1).decode("ascii", errors="ignore")


def _should_extract_html(text: str, content_type: str) -> bool:
    mime = content_type.split(";", 1)[0].strip().lower()
    if mime in {"text/html", "application/xhtml+xml"}:
        return True
    sample = text.lstrip()[:500].lower()
    return (
        sample.startswith("<!doctype html")
        or sample.startswith("<html")
        or "<html" in sample[:200]
    )


def _collapse_whitespace(value: str) -> str:
    lines = [re.sub(r"[ \t\f\v]+", " ", line).strip() for line in value.splitlines()]
    collapsed: list[str] = []
    blank = False
    for line in lines:
        if not line:
            if not blank and collapsed:
                collapsed.append("")
            blank = True
            continue
        collapsed.append(line)
        blank = False
    return "\n".join(collapsed).strip()


class _HTMLTextExtractor(HTMLParser):
    """Collect visible text and the document title."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.chunks: list[str] = []
        self.title_parts: list[str] = []
        self._skip_depth = 0
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lowered = tag.lower()
        if lowered in _SKIP_TAGS:
            self._skip_depth += 1
            return
        if lowered == "title":
            self._in_title = True
        if lowered in _BLOCK_TAGS:
            self.chunks.append("\n")

    def handle_endtag(self, tag: str) -> None:
        lowered = tag.lower()
        if lowered in _SKIP_TAGS:
            if self._skip_depth:
                self._skip_depth -= 1
            return
        if lowered == "title":
            self._in_title = False
        if lowered in _BLOCK_TAGS:
            self.chunks.append("\n")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._in_title:
            self.title_parts.append(data)
            return
        self.chunks.append(data)
