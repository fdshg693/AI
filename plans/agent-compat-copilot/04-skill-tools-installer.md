---
type: Plan Step
status: done
---

# Step 4: skill-tools で Copilot のフックを配置・登録する

> [00-overview.md](00-overview.md) の続き。**前段（`catalog.py` に copilot を受け付けさせる）は 03 の生成物をコミットする前に `tools` へ入れる。** registrar 本体は 03 の `catalog.json` ができてから。

## やること

`skill-tools hooks install --agent copilot <hook-id>`（と `hooks sync`・`update`・`remove`）が、生成物を Copilot の配置先にコピーし、Copilot が読む hooks 設定ファイル（リポジトリは `.github/hooks/agent-tooling.json`、`--global` は `~/.copilot/hooks/agent-tooling.json`）へ登録できるようにする。

## 読むべきファイル

- 入口（必読）: `maintenance/docs/hook-distribution.md`、`tools/skill-tools/docs/hooks.md`
- agent ごとの分岐の手本: `tools/skill-tools/skill_tools/hooks/catalog.py`（`AGENTS`・許可キー）、`registrars.py`（cursor・antigravity の分岐、ファイル単位の登録）
- テスト: `tools/skill-tools/tests/` の hooks 関連（`rg -l antigravity tools/skill-tools/tests`）
- マニフェスト: `.skill-tools/manifest.json` の `hooks[].registrations` の形

## 触るファイル

- 変更（前段）: `tools/skill-tools/skill_tools/hooks/catalog.py`（`AGENTS` に `copilot`、`_REGISTRATION_KEYS`）
- 変更: `tools/skill-tools/skill_tools/hooks/registrars.py`（`DEFAULT_INSTALL_DIRS`・`GLOBAL_INSTALL_DIRS`・`_GLOBAL_REGISTRATION_FILES`、`_command_fields`・`_global_command_fields`、`build_entry`（`matcher` を entry に残す。いまは cursor だけ）、`version` の setdefault・空判定など Cursor 固有の分岐（137・184・208・239・296・399 行目付近）を copilot も通す。Cursor の entry には `type` が無いが Copilot は `type: "command"` を付ける）
- 変更: `tools/skill-tools/pyproject.toml`（版を上げる。前例 fde5212）
- 変更: `tools/skill-tools/README.md`・`docs/hooks.md`（既定の配置先・登録ファイルの表）
- 変更: `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`（256 行目付近の agent 一覧）
- 変更: `tools/skill-tools/tests/`（カタログの受け付け、登録・冪等・削除）
- 変更: `maintenance/docs/hook-distribution.md`（配置先・登録ファイル。対象エージェント一覧は 03 で直す）

## 決定事項・注意点

- **登録ファイルの形は Cursor と同じ** `{"version": 1, "hooks": {"<event>": [entry]}}`。Cursor の registrar の分岐（共有ファイルに既存エントリを壊さずマージ、空になったら消す）を流用し、ファイル名だけを変える。Copilot は `.github/hooks/` の `*.json` を全部読むので、ほかのファイルには触れない。
- **entry の形**: プロジェクト範囲は `{"type": "command", "command": "python .github/hooks/agent-tooling/<x>.py", "cwd": ".", "timeout": N, "matcher": "..."}`（既存エージェントと同じルート相対パス。`cwd` はリポジトリルート基準なので、サブディレクトリから起動しても解決する。絶対パスにしないので manifest のハッシュがマシンに依存しない）。`--global` は `_global_command_fields` で絶対パス（`cwd` なし）。`command` は Windows では PowerShell、それ以外では bash で実行される（Windows で `python "<path>"` が動くのは 01 で確認済み）。インタープリタ名は既存の `_python_command()`（Windows は `python`、ほかは `python3`）。`matcher` は entry に直接書く（Claude の入れ子は使わない）。`timeout` は Copilot が `timeoutSec` の別名として読むので変換しない（`build_entry` がそのまま写す）。既定の作業ディレクトリはリポジトリルート（`copilot help hooks`。02 で確認）なので `cwd: "."` は念のための明示で、無くても解決する。03 の実機確認でサブディレクトリからの起動を確かめる。`exec`+`args`（シェルを通さない）は CLI だけで cloud agent が読まないので使わない。
- **配置先**: リポジトリは `.github/hooks/agent-tooling/`（生成物の `.py`）、`--global` は `~/.copilot/hooks/agent-tooling/`（`COPILOT_HOME` には追従しない。`GLOBAL_INSTALL_DIRS` は home からの固定相対パスで、環境変数で動かすと install と remove の間でずれるため。`COPILOT_HOME` を使う人は `global_destinations` の設定で上書きする）。`.github/hooks/` の直下に `.py` を置いても Copilot は `*.json` しか読まないので害はないが、サブディレクトリに分ける。
- リポジトリのフックはフォルダーを信頼するまで走らない。インストール後の案内に書く（`-p` で試すときは `--trust-folder`）。
- cloud agent はリポジトリの `.github/hooks/*.json` を読むが、絶対パスのコマンドは sandbox に存在しない。`agent_sessions`・`notify` は cloud で意味がないので、`.github/hooks/agent-tooling.json` と `.github/hooks/agent-tooling/` を gitignore して手元専用にする前提で書く（06 でアンブレラと各サブモジュールの `.gitignore`）。skill-tools で他プロジェクトへ入れた場合は gitignore されないので、インストール後の案内に「`.github/hooks/agent-tooling*` をコミットしない（cloud agent でも読まれる）」と出す。

## ルール更新ポイント

- `tools/skill-tools/docs/hooks.md`・`README.md` の配置先・登録ファイル表、`tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` の agent 一覧、`maintenance/docs/hook-distribution.md` の配置先（このステップ）。

## 実行中に判明した変更

- 02 実施時（2026-12-04）: `copilot help hooks` に「コマンドはリポジトリルートで走る（リポジトリ外ではカレント）」とあり、プロジェクト範囲のルート相対パスはそのまま解決する。「entry の形」の `cwd` の説明を更新した。

- 04 実施時（2026-12-04）: `copilot --trust-folder -p` はサブディレクトリから起動するとそのディレクトリしか信頼せず、ルートの `.github/hooks/` を読まない（ログに「Skipped repository hooks ... trusts only ...」）。リポジトリルートから起動すると、installer で入れた `agent_sessions`（開始で登録・終了で削除）と `notify` がエラーなく走ることを確かめた。docs/hooks.md の注意に書いた。サブディレクトリからの起動は対話モードで保存済みの信頼がある場合に限られ、`-p` では確かめられていない。
- 04 実施時: Copilot の注意（信頼・gitignore）は `hooks install`／`update` の警告として出す（プロジェクト範囲のときだけ）。版は 0.15.0。`maintenance/docs/hook-distribution.md` の対象エージェント一覧・`notify-helper-mac` の agent 一覧（03 で漏れていた分）もここで直した。

## 進め方

- **実行主体**: メインエージェント。`tools` サブモジュールでコミットし、アンブレラのポインタを更新。
- **TODO化**: 前段（`catalog.py`＋テスト、03 のコミット前に `tools` へ push）で 1 TODO、registrar＋テスト（＋installer 経由の実機確認）で 1 TODO、ドキュメントで 1 TODO。
