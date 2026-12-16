---
type: Plan
status: implementing-done
---

## 実装ステータス

完了記録: [progress/01-implementation-notes.md](progress/01-implementation-notes.md)

- [x] [01-claude-hook-copilot-guard.md](01-claude-hook-copilot-guard.md) — 生成する Claude 用フックの入口に「Copilot CLI から起動されたら何もしない」判定を入れる

# GitHub Copilot 対応の後続 実装プラン - 概要

ラフプラン [rough/01-initial-idea.md](rough/01-initial-idea.md) の「1. Copilot から読まれる Claude 用フックの扱い」の案 A を実装する。ラフプランの 2（VS Code の旧チャット `chatSessions`）と 3（実機で確かめていない点）は、需要か実機が揃うまでこのプランの範囲外にする。着手するときにこのフォルダへステップを足すか、別のプランにする。

## 要件

- `agent-tooling` が生成する Claude 用フック（`generated/claude/*.py` の全部）は、Copilot CLI から起動されたら（`COPILOT_CLI=1` で、Claude Code の印 `CLAUDECODE` が未設定か空のとき）何もせずに exit 0 で終わる。
- 判定は生成時に 1 か所で入れ、アダプタのソース（`adapters/claude/*.py`）を 1 本ずつ直さない。
- Claude Code から起動されたときの動きは変えない。
- いま Copilot の起動で出ている `Stop` のエラー（`args` が捨てられ、`python` がペイロードをコードとして評価する）は消えない。これは許容する（案 B は採らない）。

## 実装ステップ

1. [01-claude-hook-copilot-guard.md](01-claude-hook-copilot-guard.md) — ビルダーに判定の差し込みを足し、生成し直し、テストと文書を更新し、アンブレラと各サブモジュールのフックを入れ直す

## 主要な決定事項

| 決定                                                                                 | 理由                                                                                                                                                                              |
| ------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 案 A だけを入れる（`command` は `command` + `args` 形式のまま）                      | 案 B（文字列の `command`）にすると Copilot が毎回スクリプトまで読み込み、起動がいまより重くなる。今の害は 1 回あたり約 0.7 秒の起動と `Stop` のエラーログだけで、安全面の害は無い |
| 判定はアダプタのソースではなく `build.py` が `claude:*` の生成物へ差し込む           | 対象が 16 本（共通 4 本＋Claude 専用 12 本）あり、ソースごとに書くと足し忘れが出る。新しく Claude 用フックを足したときも自動で入る                                                |
| `COPILOT_CLI=1` に加え、Claude Code の印（`CLAUDECODE`）が未設定か空のときだけ終わる | Copilot のシェルから `claude` を起動すると、`COPILOT_CLI` が子に引き継がれて Claude 側のフックまで止まるおそれがある。Claude Code の印があれば Claude 側を優先する                |
| VS Code の Copilot ハーネスはこのプランで扱わない                                    | `COPILOT_CLI` を渡すかが未確認（`copilot-hooks` の環境変数表は CLI の記載）。確かめられたらこのプランかラフプランに書き足す                                                       |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルはステップを参照。パスは `agent-compat/hooks/agent-tooling/` からの相対）

### 新規

- なし

### 変更

- `agent_tooling/hooks/build/build.py`
- `agent_tooling/hooks/generated/claude/*.py`（再生成）
- `tests/test_builder.py`
- `tests/claude_hooks/test_claude_only_hooks.py`（または新規 `tests/claude_hooks/test_copilot_guard.py`）
- `tests/claude_hooks/conftest.py`・`tests/conftest.py`
- `agent_tooling/hooks/generated/README.md`
- `agent_tooling/hooks/AGENTS.md`
- `../../docs/differences/copilot.md`（`agent-compat/docs/differences/copilot.md`）
- アンブレラの `plans/copilot-followups/rough/01-initial-idea.md`（`status: promoted`）

## ルール更新ポイント

- `agent_tooling/hooks/AGENTS.md`（Step 1）: 「ビルド契約」「Claude 専用フック」「GitHub Copilot」「テスト」の各節に、判定とテストでの環境変数の扱いを書く。
- `agent_tooling/hooks/generated/README.md`（Step 1）: `claude/` の生成物に判定が入ることを 1 行。

## 進め方

- **TODO化**: Step 1 だけなので、ステップファイルの「進め方」に従う。
