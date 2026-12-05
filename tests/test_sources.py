"""File, URL, and stdin loading."""

import io
import urllib.error
from pathlib import Path

import pytest

from grok_ja_summarizer.errors import SourceError
from grok_ja_summarizer.sources import SOURCE_BYTE_LIMIT, fetch_url, html_to_text, load_source

HTML = """\
<html><head><title>月とコーヒー</title><style>p { color: red; }</style></head>
<body><script>var secret = "leak";</script><p>夜9時まで営業します。</p></body></html>
"""


def test_html_to_text_drops_script_and_style_and_keeps_title():
    text = html_to_text(HTML)
    assert "月とコーヒー" in text
    assert "夜9時まで営業します。" in text
    assert "leak" not in text
    assert "color" not in text
    assert "<p>" not in text


def test_read_text_file_and_html_file(tmp_path: Path):
    note = tmp_path / "note.txt"
    note.write_text("  本文です。  \n", encoding="utf-8")
    assert load_source(str(note)) == "  本文です。  \n"

    page = tmp_path / "page.html"
    page.write_text(HTML, encoding="utf-8")
    extracted = load_source(str(page))
    assert "夜9時まで営業します。" in extracted
    assert "leak" not in extracted


def test_missing_file_and_binary_file(tmp_path: Path):
    with pytest.raises(SourceError, match="File not found"):
        load_source(str(tmp_path / "missing.txt"))

    binary = tmp_path / "bad.txt"
    binary.write_bytes(b"\xff\xfe not utf-8")
    with pytest.raises(SourceError, match="UTF-8"):
        load_source(str(binary))


def test_file_over_the_byte_limit(tmp_path: Path, monkeypatch):
    monkeypatch.setattr("grok_ja_summarizer.sources.SOURCE_BYTE_LIMIT", 8)
    big = tmp_path / "big.txt"
    big.write_text("123456789", encoding="utf-8")
    with pytest.raises(SourceError, match="exceeds 8 bytes"):
        load_source(str(big))
    assert SOURCE_BYTE_LIMIT == 2_000_000


class _Response:
    def __init__(self, body: bytes, content_type: str, url: str):
        self._body = body
        self.headers = {"Content-Type": content_type}
        self._url = url

    def read(self, _n: int = -1) -> bytes:
        return self._body

    def geturl(self) -> str:
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def test_fetch_plain_text_and_html(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        seen["timeout"] = timeout
        seen["agent"] = request.get_header("User-agent")
        if request.full_url.endswith("/plain"):
            return _Response("こんにちは".encode(), "text/plain; charset=utf-8", request.full_url)
        return _Response(HTML.encode(), "text/html; charset=UTF-8", request.full_url)

    monkeypatch.setattr("grok_ja_summarizer.sources.urllib.request.urlopen", fake_urlopen)

    assert fetch_url("https://example.com/plain") == "こんにちは"
    assert "grok-ja-summarizer" in seen["agent"]
    assert seen["timeout"] == 20.0

    page = fetch_url("https://example.com/article")
    assert "夜9時まで営業します。" in page
    assert "leak" not in page


def test_fetch_shift_jis(monkeypatch):
    body = "こんにちは".encode("cp932")

    def fake_urlopen(request, timeout):
        return _Response(body, "text/plain; charset=shift_jis", request.full_url)

    monkeypatch.setattr("grok_ja_summarizer.sources.urllib.request.urlopen", fake_urlopen)
    assert fetch_url("https://example.com/sjis") == "こんにちは"


def test_fetch_rejects_non_http_and_bad_redirect(monkeypatch):
    with pytest.raises(SourceError, match="http and https"):
        fetch_url("ftp://example.com/file")
    with pytest.raises(SourceError, match="http and https"):
        load_source("file:///etc/passwd")

    def fake_urlopen(request, timeout):
        return _Response(b"secret", "text/plain", "file:///etc/passwd")

    monkeypatch.setattr("grok_ja_summarizer.sources.urllib.request.urlopen", fake_urlopen)
    with pytest.raises(SourceError, match="http and https"):
        fetch_url("https://example.com/redirect")


def test_fetch_http_error_timeout_and_oversize(monkeypatch):
    def http_error(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 404, "Not Found", hdrs=None, fp=None)

    monkeypatch.setattr("grok_ja_summarizer.sources.urllib.request.urlopen", http_error)
    with pytest.raises(SourceError, match="HTTP 404"):
        fetch_url("https://example.com/missing")

    def timed_out(request, timeout):
        raise TimeoutError("slow")

    monkeypatch.setattr("grok_ja_summarizer.sources.urllib.request.urlopen", timed_out)
    with pytest.raises(SourceError, match="Timed out"):
        fetch_url("https://example.com/slow")

    monkeypatch.setattr("grok_ja_summarizer.sources.SOURCE_BYTE_LIMIT", 4)

    def huge(request, timeout):
        return _Response(b"12345", "text/plain", request.full_url)

    monkeypatch.setattr("grok_ja_summarizer.sources.urllib.request.urlopen", huge)
    with pytest.raises(SourceError, match="exceeds 4 bytes"):
        fetch_url("https://example.com/huge")


def test_stdin_and_tty():
    assert load_source("-", stdin=io.StringIO("標準入力")) == "標準入力"
    assert load_source(None, stdin=io.StringIO("省略")) == "省略"

    class Tty(io.StringIO):
        def isatty(self) -> bool:
            return True

    with pytest.raises(SourceError, match="No input"):
        load_source(None, stdin=Tty())
    with pytest.raises(SourceError, match="No input"):
        load_source("-", stdin=Tty())


def test_stdin_byte_limit(monkeypatch):
    monkeypatch.setattr("grok_ja_summarizer.sources.SOURCE_BYTE_LIMIT", 4)
    with pytest.raises(SourceError, match="exceeds 4 bytes"):
        load_source("-", stdin=io.StringIO("abcdef"))
