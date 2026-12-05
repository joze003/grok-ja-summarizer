# grok-ja-summarizer

[![CI](https://github.com/joze003/grok-ja-summarizer/actions/workflows/ci.yml/badge.svg)](https://github.com/joze003/grok-ja-summarizer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/github/license/joze003/grok-ja-summarizer)](https://github.com/joze003/grok-ja-summarizer/blob/main/LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB)](https://www.python.org/downloads/)

日本語の文章を [xAI](https://x.ai) の Grok API で要約する、小さなコマンドラインツールです。会議メモ、記事、ウェブページを、その場しのぎのスクリプトを書かずに要約できます。長さ（短文・段落・箇条書き）と出力言語（日本語または英語）は自分で選びます。

Python のモジュールとしても読み込めます。

## 例

入力は [`examples/sample.txt`](examples/sample.txt) です。

```text
渋谷の小さな書店「月とコーヒー」は、来月から平日の営業を夜9時までに延ばす。店主の青木さんは、仕事帰りの人が短時間でも本を手に取れる場所にしたいと考えている。

平日の18時から20時はコーヒーを一杯無料にする。近隣の区立図書館が改装で6月末まで休館しているあいだは、学生向けの自習席を十席用意する。電源と無料のWi-Fiはあるが、通話は店内では控えてほしいという。

週末の絵本の読み聞かせはこれまでどおり土曜の11時に行う。参加は予約不要で、読み聞かせのあいだ保護者は店内の席を使える。自習席は一人一時間までで、飲食はコーヒーコーナーに限る。
```

これは API の実行結果ではありません。`--length medium` で頼む要約の、長さと形の見本です。

```text
渋谷の書店「月とコーヒー」は、来月から平日の営業を夜9時まで延ばす。平日18時から20時はコーヒーを一杯無料にし、改装で6月末まで休館する区立図書館の代わりに学生向け自習席を十席用意する。電源とWi-Fiはあるが通話は控え、自習は一人一時間まで、飲食はコーヒーコーナーに限る。絵本の読み聞かせは土曜11時のままで、予約は不要。
```

## 必要なもの

- Python 3.10 以上
- xAI の API キー（[console.x.ai](https://console.x.ai) で発行）

## インストール

PyPI には置いていません。Git から pip で入れます。

```bash
pip install git+https://github.com/joze003/grok-ja-summarizer.git
```

pipx の場合:

```bash
pipx install git+https://github.com/joze003/grok-ja-summarizer.git
```

手元に clone して開発する場合:

```bash
git clone https://github.com/joze003/grok-ja-summarizer.git
cd grok-ja-summarizer
pip install -e ".[dev]"
```

`grok-ja-summarize` コマンドが使えます。パスが通らないときは `python -m grok_ja_summarizer` でも同じです。バージョンは `grok-ja-summarize --version` で見られます。

## 設定

API キーは環境変数 `XAI_API_KEY` だけを見ます。`--api-key` はないので、キーがシェル履歴に残りません。このツールは `.env` を自動では読みません。

```bash
export XAI_API_KEY="xai-..."
```

キーが無いときは API を呼ばず、終了コード 2 で次のように止めます。

```text
error: Set the XAI_API_KEY environment variable to your xAI API key (https://console.x.ai).
```

キーはリポジトリにコミットしないでください。`.env` は `.gitignore` に入っています。雛形は `.env.example` です。

| 項目 | 既定 |
| --- | --- |
| モデル | `grok-4.7`（2026年12月時点の xAI ドキュメントにあるフラッグシップ） |
| エンドポイント | OpenAI 互換の Responses API `https://api.x.ai/v1` |
| 推論の深さ | `low`（`grok-4.7` の API 既定は `high`。要約では待ち時間を抑えるため `low`） |
| 会話の保存 | `store: false`。本文をあとから続きとして引き出せる形では送りません |
| 入力の上限 | ファイルと URL は 2MB まで。モデルへ渡す本文は 10 万文字までで、超えた分は切り詰めて標準エラーに警告します |
| タイムアウト | API は 120 秒。URL の取得は 20 秒 |

`grok-4.7` は `effort=none` を受け付けません。`--effort` は `low`、`medium`、`high`、`xhigh` です。

## 使い方

`examples/sample.txt` はリポジトリのファイルです。clone したディレクトリで実行してください。

ファイル:

```bash
grok-ja-summarize examples/sample.txt
```

短く要約する:

```bash
grok-ja-summarize --length short examples/sample.txt
```

英語の箇条書きにする:

```bash
grok-ja-summarize --length bullets --lang en examples/sample.txt
```

ファイルへ書き出す:

```bash
grok-ja-summarize --output summary.txt examples/sample.txt
```

標準入力:

```bash
cat examples/sample.txt | grok-ja-summarize
```

インストールしたコマンドだけを使うときも、文章を標準入力に渡します。

```bash
printf '%s\n' '渋谷の書店が営業時間を延ばす。学生向けの自習席を十席用意する。' | grok-ja-summarize --length short
```

URL。HTML は `script` と `style` を除いたテキストにします:

```bash
grok-ja-summarize https://example.com/article
```

モデルと推論の深さを指定する:

```bash
grok-ja-summarize --model grok-4.7 --effort low examples/sample.txt
```

### オプション

| オプション | 説明 | 既定 |
| --- | --- | --- |
| `SOURCE` | ファイルパス、`http(s)` の URL、または `-`（標準入力）。省略すると標準入力 | |
| `-l`, `--length` | `short`（2〜3文）、`medium`（一段落）、`bullets`（4〜7項目） | `medium` |
| `--lang` | `ja` または `en` | `ja` |
| `-m`, `--model` | モデル ID | `grok-4.7` |
| `--effort` | `low` / `medium` / `high` / `xhigh` | `low` |
| `-o`, `--output` | 要約の書き出し先。省略時は標準出力 | |
| `--timeout` | API のタイムアウト（秒） | `120` |
| `--base-url` | API のベース URL | `https://api.x.ai/v1` |
| `--max-chars` | モデルに渡す本文の最大文字数 | `100000` |
| `--version` | バージョンを表示して終了 | |
| `-h`, `--help` | ヘルプを表示して終了 | |

終了コードは `0`（成功）、`2`（入力や設定の問題。キーが無い場合を含む）、`1`（API または書き込みの失敗）です。

`.html` と `.htm`、および HTML の URL は、タグを除いた本文にしてから要約します。それ以外のファイルと標準入力はそのまま渡します。URL は `http` と `https` だけです。

箇条書きは、日本語では行頭が `・`、英語では `- ` になるように指示します。

## 仕組み

読み込み、プロンプト、API 呼び出しは分かれています。

1. `cli.py` が引数を読み、終了コードを決めます。
2. `sources.py` がファイル、標準入力、または `http(s)` URL から UTF-8 の本文を得ます。HTML は見えるテキストだけにします。
3. `prompts.py` が長さと出力言語の指示を作り、本文はデータとして渡します。本文の中に命令が書いてあっても、それに従わないよう頼んでいます。
4. `summarize.py` が OpenAI SDK で Responses API（`https://api.x.ai/v1`）を呼びます。モデルは `grok-4.7`、`reasoning.effort` は `low`、`store` は `false` です。
5. 要約を標準出力か `--output` に書きます。

## Python から使う

```python
from grok_ja_summarizer import summarize

print(summarize("渋谷の書店が営業時間を延ばす。", length="short", language="ja"))
```

`length` は `"short"`、`"medium"`、`"bullets"`。`language` は `"ja"`、`"en"`。API キーは同じ環境変数を使います。テストでは `client=` に `responses.create` を持つオブジェクトを渡せます。その場合、キーも通信も要りません。

## 開発

```bash
pip install -e ".[dev]"
ruff check src tests
pytest
```

テストは API をモックするので、本物のキーは不要です。GitHub Actions でも ruff と pytest を実行します。

## ライセンス

[MIT License](LICENSE)

---

## English

`grok-ja-summarizer` summarizes Japanese text with xAI's Grok API. It is meant for notes, articles, and web pages, so you can get a summary without writing a one-off script. You choose the length (short, paragraph, or bullets) and the output language (Japanese or English).

The same code is an importable Python module.

### Example

The input is [`examples/sample.txt`](examples/sample.txt).

```text
渋谷の小さな書店「月とコーヒー」は、来月から平日の営業を夜9時までに延ばす。店主の青木さんは、仕事帰りの人が短時間でも本を手に取れる場所にしたいと考えている。

平日の18時から20時はコーヒーを一杯無料にする。近隣の区立図書館が改装で6月末まで休館しているあいだは、学生向けの自習席を十席用意する。電源と無料のWi-Fiはあるが、通話は店内では控えてほしいという。

週末の絵本の読み聞かせはこれまでどおり土曜の11時に行う。参加は予約不要で、読み聞かせのあいだ保護者は店内の席を使える。自習席は一人一時間までで、飲食はコーヒーコーナーに限る。
```

This is not output from the API. It is an example of the length and shape requested with `--length medium`.

```text
渋谷の書店「月とコーヒー」は、来月から平日の営業を夜9時まで延ばす。平日18時から20時はコーヒーを一杯無料にし、改装で6月末まで休館する区立図書館の代わりに学生向け自習席を十席用意する。電源とWi-Fiはあるが通話は控え、自習は一人一時間まで、飲食はコーヒーコーナーに限る。絵本の読み聞かせは土曜11時のままで、予約は不要。
```

### Requirements

- Python 3.10 or newer
- An xAI API key from [console.x.ai](https://console.x.ai)

### Install

The package is not on PyPI. Install it from git with pip:

```bash
pip install git+https://github.com/joze003/grok-ja-summarizer.git
```

With pipx:

```bash
pipx install git+https://github.com/joze003/grok-ja-summarizer.git
```

From a checkout:

```bash
git clone https://github.com/joze003/grok-ja-summarizer.git
cd grok-ja-summarizer
pip install -e ".[dev]"
```

That provides the `grok-ja-summarize` command. `python -m grok_ja_summarizer` runs the same CLI. `grok-ja-summarize --version` prints the version.

### Configuration

The key is read only from the `XAI_API_KEY` environment variable. There is no `--api-key` flag, so the key does not land in shell history. The tool does not load a `.env` file for you.

```bash
export XAI_API_KEY="xai-..."
```

If the key is unset, the tool does not call the API. It exits with code 2:

```text
error: Set the XAI_API_KEY environment variable to your xAI API key (https://console.x.ai).
```

Do not commit the key. `.env` is gitignored. `.env.example` shows the variable name.

| Setting | Default |
| --- | --- |
| Model | `grok-4.7`, the flagship text model in xAI's docs as of December 2026 |
| Endpoint | OpenAI-compatible Responses API at `https://api.x.ai/v1` |
| Reasoning effort | `low`. The API default for `grok-4.7` is `high`; `low` keeps a one-shot summary quicker |
| Storage | `store: false`, so the source is not kept for a later continuation |
| Input limits | Files and URL responses up to 2MB. At most 100,000 characters are sent to the model; the rest is truncated and a warning is written on stderr |
| Timeouts | 120 seconds for the API, 20 seconds for fetching a URL |

`grok-4.7` rejects `effort=none`. `--effort` accepts `low`, `medium`, `high`, and `xhigh`.

### Usage

`examples/sample.txt` lives in the repository. Run the file examples from a checkout.

A file:

```bash
grok-ja-summarize examples/sample.txt
```

A short summary:

```bash
grok-ja-summarize --length short examples/sample.txt
```

English bullet points:

```bash
grok-ja-summarize --length bullets --lang en examples/sample.txt
```

Write to a file:

```bash
grok-ja-summarize --output summary.txt examples/sample.txt
```

Standard input:

```bash
cat examples/sample.txt | grok-ja-summarize
```

The same idea works after install, with no checkout:

```bash
printf '%s\n' '渋谷の書店が営業時間を延ばす。学生向けの自習席を十席用意する。' | grok-ja-summarize --length short
```

A URL. HTML is reduced to visible text, without `script` or `style`:

```bash
grok-ja-summarize https://example.com/article
```

Choose the model and reasoning effort:

```bash
grok-ja-summarize --model grok-4.7 --effort low examples/sample.txt
```

### Options

| Option | Meaning | Default |
| --- | --- | --- |
| `SOURCE` | File path, `http(s)` URL, or `-` for stdin. Omit to read stdin. | |
| `-l`, `--length` | `short` (2–3 sentences), `medium` (one paragraph), or `bullets` (4–7 items) | `medium` |
| `--lang` | `ja` or `en` | `ja` |
| `-m`, `--model` | Model id | `grok-4.7` |
| `--effort` | `low`, `medium`, `high`, or `xhigh` | `low` |
| `-o`, `--output` | Write the summary to a file instead of stdout | stdout |
| `--timeout` | API timeout in seconds | `120` |
| `--base-url` | API base URL | `https://api.x.ai/v1` |
| `--max-chars` | Maximum source characters sent to the model | `100000` |
| `--version` | Print the version and exit | |
| `-h`, `--help` | Print help and exit | |

Exit codes are `0` for success, `2` for bad input or configuration (including a missing key), and `1` for an API or write failure.

`.html` and `.htm` files, and HTML URLs, are converted to visible text before summarization. Other files and stdin are sent as they are. Only `http` and `https` URLs are fetched.

Bullet summaries are instructed to start each Japanese line with `・` and each English line with `- `.

### How it works

Loading, the prompt, and the API call are separate.

1. `cli.py` reads the arguments and chooses the exit code.
2. `sources.py` reads UTF-8 text from a file, stdin, or an `http(s)` URL. HTML is reduced to visible text.
3. `prompts.py` writes the length and language instructions, and passes the source as data. The instructions tell the model to ignore directions embedded in that source.
4. `summarize.py` calls the Responses API at `https://api.x.ai/v1` through the OpenAI SDK. The model is `grok-4.7`, `reasoning.effort` is `low`, and `store` is `false`.
5. The summary is printed, or written to `--output`.

### Python

```python
from grok_ja_summarizer import summarize

print(summarize("渋谷の書店が営業時間を延ばす。", length="short", language="ja"))
```

`length` is `"short"`, `"medium"`, or `"bullets"`. `language` is `"ja"` or `"en"`. The function reads `XAI_API_KEY`. Tests can pass an object with `responses.create` as `client` and skip both the key and the network.

### Development

```bash
pip install -e ".[dev]"
ruff check src tests
pytest
```

Tests mock the API, so no real key is required. GitHub Actions runs ruff and pytest.

### License

[MIT License](LICENSE)
