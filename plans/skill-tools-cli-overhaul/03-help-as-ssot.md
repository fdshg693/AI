---
type: Plan Step
status: implementing-done
---

# Step 3: `--help` を正本にし、ヘルプページを生成し、commands.md を削除する

> [02-unify-subcommands.md](02-unify-subcommands.md) の新しいコマンド体系と `build_parser()` が前提。

## やること

- `docs/commands.md` の内容を、各サブパーサーの `help`（一覧での 1 行）・`description`（挙動）・`epilog`（例）に移す。例は `RawDescriptionHelpFormatter` 系で改行を保つ。移すのは「利用者がコマンドを使うのに要る情報」だけで、無駄に詳細な記述（内部実装の説明、他 docs と重複する設定・安全性の解説）は捨てるか、該当する概念 docs へのポインタ 1 行にする。
- 生成器 `skill_tools/cli/help_doc.py` を作る: `build_parser(prog="skill-tools")` を再帰的にたどり、トップレベルと全サブコマンド（入れ子含む）の `format_help()` を、コマンドごとの `##`/`###` 見出し + コードブロックで 1 枚の Markdown にする。先頭に「生成物・手編集禁止・生成元 skill-tools の版」を書く。版は作業ツリーの `pyproject.toml` を読む `tool_version()`（`cli/__init__.py`）から取る（`importlib.metadata` は editable インストール時の古い版を返すので使わない）。`python -m skill_tools.cli.help_doc [--write PATH | --check PATH]` で呼べるようにする。
- アンブレラの `.prettierignore` に `tools/skill-tools/docs/cli-reference.md` を足してから（pre-commit の prettier が生成物を整形しないように）、初回生成して `docs/cli-reference.md` をコミットする。
- `docs/commands.md` を削除し、skill-tools 内のリンク（README・AGENTS.md・`docs/safety.md`・`configuration.md`・`projects.md`・`index-and-search.md`・`link-mode-and-store.md`）を `cli-reference.md` の見出しアンカーか、`skill-tools <cmd> --help` の案内へ張り替える。
- README の「コマンド」節は、グループの一覧と「詳細は `skill-tools <group> --help`／[docs/cli-reference.md]」だけにする。

## 読むべきファイル・実行推奨Grep

**移す中身を把握するため（優先度: 高）**

- 読む: `tools/skill-tools/docs/commands.md` 全体（230 行）— 節ごとに「help へ移す／概念 docs に既にある／捨てる」を仕分ける
- 読む: Step2 後の `skill_tools/cli/` の各 `add_parser` — 既存の `help`/`description` の書きぶり

**リンクの張り替え先を確認するため（優先度: 高）**

- Grep: `commands\.md` in `tools/skill-tools/` — 張り替え対象
- 読む: `tests/test_docs_links.py` — アンカー解決の規則（生成ページの見出しがアンカーになる形にする）

## 触るファイル

### 新規

- `skill_tools/cli/help_doc.py` — 生成器
- `docs/cli-reference.md` — 生成物
- `tests/test_help_doc.py` — 生成器のテスト（全サブコマンドが見出しとして出る、出力が決定的、`--check` が差分で非 0）

### 変更

- `skill_tools/cli/` の各パーサー定義 — `help`/`description`/`epilog`
- `README.md`・`AGENTS.md`・`docs/safety.md`・`docs/configuration.md`・`docs/projects.md`・`docs/index-and-search.md`・`docs/link-mode-and-store.md`（commands.md へのリンクの張り替え。旧コマンド名の書き換えは Step2 で済んでいる）
- アンブレラの `.prettierignore` — 生成物を除外（アンブレラ本体のコミット）

### 削除

- `docs/commands.md`

## 決定事項・注意点／落とし穴

- **出力の決定性**: argparse の折り返し幅は端末幅（`COLUMNS`）に依存する。生成器は formatter の幅を固定（例: 100）してから `format_help()` を呼ぶ。また argparse のヘルプ書式は Python のマイナー版で変わる（3.13 でオプション表記が変化）ので、生成はアンブレラの `.python-version`（3.13）の環境で行う前提にし、skill-tools の `requires-python` 下限（3.11）で走るテストでは「生成物と完全一致」を検査しない（一致の検査は Step4 の pre-commit 側に置く）。テストは構造（全コマンドの見出しがある等）だけを見る。
- **prog 名**: `prog` を `skill-tools` に固定する（`python -m` 経由だと `__main__.py` になる）。
- **その他の決定性**: 改行は LF 固定（`newline="\n"`。Windows 端末でも同じ出力）。Python 3.14 以降の argparse の色付けを切る（`NO_COLOR` を立てる／`color=False`）。
- **Step4 が入るまでの版のずれ**: 初回生成のコミットでも自動パッチバンプが走るので、生成物のヘッダーの版は 1 つ古くなり得る。Step4 の動作確認のコミットで解消するので、ここでは気にしない。
- `test_docs_links.py` は `docs/*.md` を走査するので生成物も対象になる。生成物にはリンクを書かない（見出しとコードブロックだけ）ようにして誤検知を避ける。
- 例は Windows/PowerShell 前提のパス（`C:\src\ai`）が多い。`--help` に移すときは OS 非依存の相対パスか `<repo>` のようなプレースホルダにする。
- 版: help 文言の変更は挙動変更ではないので版はフック任せ（Step2 で 0.18.0 にしているので、同じ版の CHANGELOG 項目に「docs/commands.md を廃止し --help に一本化」を 1 行足すのは可）。

## ルール更新ポイント

- `tools/skill-tools/AGENTS.md`: 「コマンドごとの挙動 → docs/commands.md」の行を、「コマンドごとの挙動・例の正本は `--help`（パーサーの `help`/`description`/`epilog`）。挙動を変えたら同じ変更で直す。`docs/cli-reference.md` は生成物で手編集しない（pre-commit が作る）」に置き換える。

## 進め方

- メインのエージェントが実行。TODO は (a) commands.md の仕分けと help への移植 (b) 生成器とテスト・初回生成 (c) commands.md 削除とリンク張り替え・README/AGENTS.md。

## 実行中に判明した変更

- 改行・箇条書き・例を保つため `cli/arguments.py` に `HelpFormatter`（段落ごとに折り返し、`- ` は箇条、字下げ行はそのまま）と `SkillToolsParser`（全サブパーサーの既定 formatter）と例の `epilog` を作る `_examples()` を足した。`RawDescriptionHelpFormatter` は使っていない。
- help の文言は既存に合わせて英語。README の「よく使うコマンド」は「コマンド」節（グループと動詞の表 + 数例）に置き換えた。詳細は [progress/03-help-notes.md](progress/03-help-notes.md)。
