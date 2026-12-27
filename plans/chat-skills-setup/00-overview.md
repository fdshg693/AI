---
type: Plan
status: implementing-in-progress
order: 1/2
blocks:
  - ../chat-skills-environments/00-overview.md # Step 2（サブモジュールの作成）の後に着手可
steps: # 上から実行順
  01-confirm-scope: done
  02-create-submodule: in-progress
  03-move-skills: todo
  99-wrap-up: todo
---

# ブラウザの AI チャット用スキルのサブモジュールを作る - 概要

## 要件

- ブラウザの AI チャットで使うスキルを、新しいサブモジュール `chat-skills/`（`fdshg693/AI-chat-skills`）で管理する。今のスキルは、ターミナルとファイルを自由に使える AI コーディングエージェントを前提にしていて、チャットにそのまま入れて最適とは限らないため。
- 既存のチャット関連スキルをそこへ移す。
- 対応するチャットは Claude・Gemini・ChatGPT の 3 つだけ。ほかへは広げない。
- 使える環境の検証とスキル作りは、次のプラン [chat-skills-environments](../chat-skills-environments/00-overview.md) で行う。
- アプリの機能（ブラウザ版 Claude Code、Artifacts など）のスキル化は急がず、[ラフプラン](../chat-app-features/rough/01-initial-idea.md)に積むだけにする。

## 実装ステップ

1. [01-confirm-scope.md](01-confirm-scope.md) — 移すスキルと、リポジトリの公開範囲をユーザーに確認する
2. [02-create-submodule.md](02-create-submodule.md) — リポジトリを作り、アンブレラにつなぎ、残りのプランを移す
3. [03-move-skills.md](03-move-skills.md) — 既存スキルを移し、参照と生成物を直す
4. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

## 主要な決定事項

| 決定                                                                                                                        | 理由                                                                                                                                                      |
| --------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 中を「チャットの中で動くスキル」`skills/` と「チャットアプリについての知識スキル」`_plugin/chat-apps-knowledge/` に分ける   | 読む相手が違う。前者はチャットの AI、後者は手元のコーディングエージェントが読む。`ai-chat-apps` は `uv` と `web-lookup` で公式ページを取るので後者        |
| `_plugin/chat-apps-knowledge` だけを `registry/ai-tools.yaml` に登録し、`skills/` は登録しない                              | 登録すると Claude Code のマーケットプレイスと公開サイトに載る。チャット用は届け方（ZIP のアップロード等）が違い、届け方は次のプランで決める               |
| `skills/` と `probes/`（検証用スキル）の `SKILL.md` は、アンブレラの走査（`meta` の自動補完・版の検査・関係グラフ）から外す | `meta:` はこのリポジトリ独自の項目で、チャットへのアップロード時に受け付けられるか未確認。対象外にする目印は、既存の `.format-samples` と同じ仕組みに足す |
| 1 つのスキルの本文は 1 か所に置き、アプリごとのコピーは作らない                                                             | 3 アプリとも `SKILL.md` 形式を取り込めるとされている（`ai-chat-apps` の機能マップ、2026-11-18）。差が要ると検証で分かったものだけ分ける                   |
| 履歴は引き継がず、移動元のコミットを移動先のコミット本文に書く                                                              | これまでのサブモジュール追加（`templates`・`mcps`）と同じく単純な取り込みで足りる                                                                         |

## ユーザーへの確認事項と回答

Step 1 で確認済み。

| 確認事項                                                                                                                                                                                  | 既定                                                                          | 回答                                              |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- | ------------------------------------------------- |
| 移すスキル。リポジトリ内でチャットを主題にしたスキルは `ai-chat-apps` の 1 つしか見つからなかった。ほかに想定しているものはあるか（別のリポジトリ、チャットに登録済みのもの等）           | `ai-chat-apps` を移す                                                         | ほかには無い。`ai-chat-apps` を移す（2026-12-28） |
| `french` も移すか。本文 2 行でツールを使わず、チャット向き。ただし移すと、次のプランの Step 4 で届け方が決まるまで、マーケットプレイス・`skill-tools`・公開サイトのどこからも配布されない | 移す                                                                          | 移してよい（2026-12-28）                          |
| 公開リポジトリでよいか                                                                                                                                                                    | 公開（ほかのサブモジュールと同じ。CI の再帰 checkout が追加の権限なしで通る） | 公開で作ってよい（2026-12-28）                    |
| 名前は `chat-skills/`・`fdshg693/AI-chat-skills` でよいか                                                                                                                                 | この名前                                                                      | `fdshg693/AI-chat-skills` でよい（2026-12-28）    |

## 変更/新規ファイル一覧

### 新規

- `chat-skills/`（サブモジュール。中身は Step 2・3）

### 変更

- `.gitmodules`、`AGENTS.md`、`README.md`、`README_EN.md`、`CONTRIBUTING.md`、`justfile`（コメント）、`lefthook.yml`
- `registry/ai-tools.yaml` とその生成物
- `maintenance/docs/`・`maintenance/lefthook/submodule.yml`・`maintenance/plugin/skills/`・`maintenance/scripts/`・`maintenance/skill-risk/`（詳細は各ステップ）
- `skills/plugins/ai-tools-knowledge/`、`skills/plugins/no-code/`

## ルール更新ポイント

- `maintenance/docs/repo-layout.md`（Step 2）: 判定基準の表に「チャット用スキル」「チャットアプリの知識」、サブモジュールの表に `chat-skills/` を足す
- `maintenance/docs/claude-code-first-skills.md`（Step 2）: 「スキル本文は Claude Code 向け」という方針の例外として `chat-skills/skills/` を書く
- `maintenance/docs/skill-md-commits.md`（Step 2）: 走査の対象外に `chat-skills/` の 2 か所を足す
- `maintenance/docs/ai-tools-config.md`・`maintenance/docs/skill-risk-maintenance.md`・`skills/AGENTS.md`（Step 3）: 新しいプラグインの置き場所
- `chat-skills/AGENTS.md`（Step 2、新規）: 対応アプリは 3 つだけ、2 つの置き場所の使い分け、公開リポジトリに書かないもの

## 進め方

- **実行主体**: メインエージェントが `steps` の順に進める。
