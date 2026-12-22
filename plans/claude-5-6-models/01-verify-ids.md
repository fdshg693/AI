---
type: Plan Step
status: implementing-in-progress
---

# Step 1: 5.6 の ID を確かめ、agentflow の SDK を上げる

## やること

- agentflow が使う claude-agent-sdk を、5.6 を正しく扱う版に上げ、`minimal_agent` と `todo_runner` で 5.6 が動くことを確かめる。
- `claude-docker` のイメージの SDK も同じ版に上げ、コンテナ内で 5.6 が動くことを確かめる。
- Cursor と Copilot で 5.6 の ID が使えるかを、ログインできる範囲で確かめる。
- 確認日・確認方法・結果をこのファイルに書き、Step 2 の `surfaces` に使う。

## 読むべきファイル・実行推奨Grep

- **SDK の更新手順（優先度: 高）**: `workflow/agentflow/AGENTS.md` のセットアップと `cores/claude` の節、`workflow/agentflow/pyproject.toml` の `claude` extra
- **モデルの記録のされ方（優先度: 高）**: `maintenance/docs/model-selection.md`「手元で確かめる ID」
- **Docker 側の構成（優先度: 高）**: `workflow/claude-docker/Dockerfile` と同フォルダの README・AGENTS.md。`issue-to-pr` がこのイメージを使うかも確かめる
- **effort の渡し方（優先度: 中）**: `workflow/agentflow/src/agentflow/cores/claude/core.py` の `ClaudeOptions`

## 触るファイル

- `workflow/agentflow/pyproject.toml`（変更）— `claude-agent-sdk` の下限を、確認できた版にする
- `workflow/claude-docker/Dockerfile`（変更）— 固定している `claude-agent-sdk` の版
- `workflow/claude-docker/claude_docker/container.py`（変更）— `ENABLE_TOOL_SEARCH=false`（下の「実行中に判明した変更」）
- `uv.lock`（変更）— アンブレラ側。`claude-agent-sdk` 以外の更新を混ぜない
- `workflow/agentflow/config.toml`（ローカル、gitignore 済み）— 確認用。今は無いので example から作る

## 決定事項・注意点／落とし穴

- **最初に作業ブランチを確かめる。** 2026-12-22 時点で `workflow`・`skills`・`agent-compat` はどれも `windows`。違っていれば `just branch-switch` で揃える。
- **まず 0.2.201 を試し、同梱の Claude Code の版を実物で確かめる。** SDK は PATH の `claude` を使わないので、手元の 2.1.354 での成功は agentflow の確認にならない。
- **`.venv` は `uv.lock` とずれている**（0.2.134）。同期せずに試すと古い CLI で確認してしまう。`.venv` はワークスペース共有なので、`uv sync --package` で他のパッケージや extra が消えないよう、同期の範囲を先に `--dry-run` で見る。
- **effort の既定に注意する。** API の既定は Sonnet 5.5 が `high`、5.6 が `medium`。agentflow は未指定なら SDK に渡さないので、置き換えだけで動作が変わりうる。`todo_runner` を 1 回動かして品質・ターン数・費用を見て、不足なら `options.claude` の `effort` を example に明記する。
- **Opus 5.6 は 30 日のデータ保持が必須。** ゼロデータ保持の組織の API キーでは 400 になる。使うキーが該当しないことを確かめる。該当するなら complex の決定をやり直す。
- **Cursor は未ログイン**（`agent --list-models` が認証エラー）。ログインはユーザーに頼む。Copilot のローカル文書の一覧は 5.5 まで。確かめられなければ `verified_at` を付けず、5.5 の surface を残す。
- 実行は課金または利用枠を使う。`max_budget_usd` は付けたまま、対象は小さい TODO にする。

## ルール更新ポイント

- なし（`workflow/agentflow/AGENTS.md` の確認記録は Step 3 で更新する）

## 確認結果

| コア                      | ID                                                                                 | 結果                                                                                                                                                                                                                                      |
| ------------------------- | ---------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Claude Code 2.1.354       | `claude-opus-5-6`・`claude-sonnet-5-6`・`opus`・`sonnet`                           | 2026-12-22 確認済み。`claude -p` の `modelUsage` に 5.6 の ID が出た                                                                                                                                                                      |
| anthropic-api             | `claude-opus-5-6`・`claude-sonnet-5-6`                                             | 2026-12-22 確認済み。claude-api スキルのモデル表（API は未実行）                                                                                                                                                                          |
| openrouter                | `anthropic/claude-opus-5.6`・`anthropic/claude-sonnet-5.6`・`google/gemini-helium` | 2026-12-22 確認済み。カタログに掲載                                                                                                                                                                                                       |
| agentflow（claude コア）  | `claude-opus-5-6`・`claude-sonnet-5-6`                                             | 2026-12-22 確認済み。claude-agent-sdk 0.2.201（同梱の Claude Code 2.1.354）、claude CLI のログイン。`minimal_agent` で両方、`todo_runner` で Sonnet の `result.json` の `model` に完全な ID が出た                                        |
| claude-docker（コンテナ） | `claude-opus-5-6`・`claude-sonnet-5-6`                                             | 2026-12-22 一部確認。SDK 0.2.201（同梱 2.1.354）のイメージで、API を差し替えた結合テストが通り、両方の ID がそのまま要求に載る（エイリアス `sonnet`・`opus` も 5.6 に解決）。**実 API は未確認**（この端末に `ANTHROPIC_API_KEY` が無い） |
| cursor                    | 5.6 の ID                                                                          | 未確認（未ログイン。`agent --list-models` が認証エラー）                                                                                                                                                                                  |
| copilot                   | `claude-sonnet-5.6`                                                                | 2026-12-22 確認済み。Copilot CLI 1.0.120 で `copilot --model` を 1 回実行。`claude-opus-5.6` は `not available` で使えない                                                                                                                |

## 実行中に判明した変更

- **コンテナの遅延ツール読み込みを切った。** 0.2.201 は、許可した 5 つのほかに `DeferredToolPlaceholder`（呼ばれない空の枠）を API に送り、許可リストを確かめる結合テストが落ちた。MCP を使わず不要な機能なので、テストは緩めず `ENABLE_TOOL_SEARCH=false` を渡した。
- **`effort` は明記しない。** 同じ小さい課題（2 タスク）を `todo_runner` で 1 回ずつ動かし、5.6 は 14 ターン・$0.123、5.5 は 12 ターン・$0.103 で、どちらも完了しテストも通った。1 回だけの比較なので、差の大小は判断できない。
- **`uv.lock` に無関係な差分が 3 行入った。** `uv lock`（0.11.32）が `zipp`・`cryptography`・`jeepney` のマーカーを外す。手で戻しても、コミット時のフックの `uv lock` が同じ形に書き直すので、そのまま入れた。パッケージの版は変わらない。
- **テストの既存の失敗。** Windows では agentflow の 19 件と issue-to-pr の 1 件（`test_runs_as_module_without_automation_configuration`）が失敗する。SDK 0.2.199 でも同じ件が失敗するので、更新とは無関係。

残り: `ANTHROPIC_API_KEY` のある端末で、`claude-docker` を `--model` に 5.6 を指定して 1 回動かす。そのとき、キーの組織がゼロデータ保持でないこと（Opus 5.6 の条件）も確かめる。Cursor はログイン後に `agent --list-models`。どちらも Step 2 の着手は妨げない。

## 進め方

- **実行主体**: メインエージェント。ログインだけユーザーに頼む。
- **TODO化**: 「SDK の更新と agentflow の確認」「claude-docker の確認」「Cursor・Copilot の確認」の 3 項目。最後の項目が未確認でも Step 2 へ進んでよい。
