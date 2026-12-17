---
type: Plan Step
status: implementing-done
---

# Step 4: agentflow の設定サンプル・既定値・推奨構成を SSOT に揃える

## やること

`workflow/agentflow/config.example.toml` の `[models]` カタログ・`models.default`・各コアのコメント例（codex / cursor / cline / copilot / copilot_cli / agy の ID）を SSOT の採用モデルに更新する。「このままコピーすれば推奨構成で動く」状態にし、ワークフロー・コンポーネントごとの推奨（例: `todo_detail_runner` の plan / split は complex、execute は daily、`allowed_models` の推奨セット、ドッグフード用）を例として明示する。`limits.claude.max_budget_usd` などの上限も、採用モデルの単価に合わせて見直す。dogfood スキルの既定 `--model haiku` も SSOT の dogfood 用モデルに揃える。

Step1 で決めた推奨（Step1 本文の採用表）:

- `models.default` を `haiku` → `sonnet`。カタログは `haiku`（simple）/ `sonnet`（daily）/ `opus`（complex）/ `fable`（role なし、明示指定用）
- `sonnet[1m]`・`opus[1m]` は、現行の Claude がすべて 1M なので削除を検討する。実機で `--model sonnet` のコンテキスト上限を確かめてから決める
- コア例: codex は daily `gpt-6.1-terra`・complex `gpt-6.2-sol`（`gpt-6.3-astra` は高額枠としてコメントで併記）、copilot_cli `claude-haiku-5.5`（`claude-haiku-4.5` から）、copilot BYOK は `gpt-4.1` をやめて OpenAI の採用 ID に、cline `cline-pass/kimi-k3.1-pro`（daily）、agy は simple `gemini-3.8-flash`・daily `gemini-4-hydrogen`・complex `gemini-4-neon`（例は daily の hydrogen を基本にし、他 2 つを併記）。cursor は daily `composer-2.5`（`grok-4.7-medium` を併記。complex は `claude-opus-5-5-high` / `gpt-6.2-sol-high` か別のコアを使う旨をコメントに。Gemini 系は不具合報告があるので例に出さない。スラッグは確認済み、実行は未確認）。未確認の ID は実 API で通るまで例のコメントに「未確認」と残す
- ドッグフード: plan / split に `sonnet`、`allowed_models = ["haiku", "sonnet", "opus"]`
- 実行時に `result.json` の `model` で、エイリアスが `claude-haiku-5-5` / `claude-sonnet-5-5` / `claude-opus-5-5` に解決されることを確かめ、SSOT の `verified_at` に反映する

## 読むべきファイル

- 優先（設定の意味と検証）: `workflow/agentflow/config.example.toml`、`workflow/agentflow/src/agentflow/common/config.py`（`models.default`・`resolve_component` の優先順・`normalize_model` のフォールバック）、`workflow/agentflow/AGENTS.md`（コアごとの節と実 API での確認記録）
- 既定値に依存するテスト: `workflow/agentflow/src/agentflow/common/test_config.py`、`cores/*/test_*_core.py`（サンプルを読み込むテストがあるかを確認）
- ドッグフード: `workflow/.claude/skills/agentflow-dogfood/SKILL.md`・`references/{findings-template,task-ideas}.md`（`haiku` 既定・1 反復 $0.02〜0.05 の実測値）
- 実行推奨 Grep: `rg -n "config.example" workflow/agentflow`（サンプルを直接読むコード・テスト）、`rg -n "haiku|sonnet|opus" workflow/agentflow/src -g '!*test*'`

## 触るファイル

- 変更 `workflow/agentflow/config.example.toml` — モデルカタログ・既定・推奨構成・コア例の ID・上限
- 変更 `workflow/agentflow/AGENTS.md` — 推奨構成の所在、モデルは SSOT に従うこと（日付付きの実 API 確認記録は書き換えず、Step3 の `allow` に入れる）
- 変更 `workflow/.claude/skills/agentflow-dogfood/SKILL.md`・`references/findings-template.md`・`references/task-ideas.md` — 既定モデル、findings に実 ID と SSOT の `reviewed_at` を書く欄、コストの目安（「1 実行 $0.5 まで」「1 反復 $0.02〜0.05」を採用モデルの単価に合わせて見直し、実測し直すまでは「要再測定」と書く。`max_budget_usd` と同じ値の根拠に揃える）
- 変更（必要なら）`workflow/agentflow/.env.example` — 新しいプロバイダのキー名

## 決定事項・注意点／落とし穴

- `config.toml` は gitignore された各自の実体。サンプルを変えても既存の `config.toml` は変わらないので、変更点を `AGENTS.md` かコミット本文で知らせる（`config.toml` を勝手に書き換えない）。
- テストのモデル名はダミーなので SSOT に合わせて書き換えない（`allow` 対象）。サンプルを読み込んで検証するテストがあれば、サンプル変更で壊れないことを `just` のテストで確認する。
- claude コアはエイリアスのまま（概要の決定事項）。エイリアスの追加・削除（`fable` 等）は Step1 の採用表に従う。
- コメントアウトされた他コアの例も「動く ID」にする。未確認のコアは「未確認」と明記し、古い確認日付の ID を推奨として残さない。
- `todo_detail_runner` の planner は `note`・`role` を見てモデルを選ぶ。`note` は「用途」と「相対コスト」が planner に伝わる文にする。

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md`: 設定サンプルのモデル ID は `registry/models.yaml` に従う（アンブレラから clone した場合）。推奨構成は `config.example.toml` が正
- `agentflow-dogfood` スキル: findings に実 ID と SSOT の版を必ず書く（メタフィールドを変えたら `meta.version` を上げる）

## 進め方

- **実行主体**: メイン。サンプル更新後に `minimal_agent` で推奨構成の 1 回実行（claude のみ）を確認する。
- **TODO化**: 「config.example.toml と AGENTS.md」「dogfood スキル」の 2 コミット（workflow サブモジュール内）→ アンブレラでポインタ更新。

## 実行中に判明した変更

- Step1 の採用表を「やること」の後に反映した（既定を `sonnet` に、`[1m]` の扱い、コア例の ID）
- 推奨構成: plan / split も既定の `sonnet` のまま（Step1 の採用表どおり）とし、`opus` はコメントで「分割が難しいとき」に示した。`allowed_models` は `["haiku", "sonnet", "opus"]` を有効化（`fable` は候補から外したのでテストの `fable` を `opus` に変えた）
- `sonnet[1m]`・`opus[1m]` は実機確認を待たずに削除した。実機確認（minimal_agent・解決先の `verified_at`）は API キーが無く実施できず、[model-refs-replacement](../model-refs-replacement/rough/01-initial-idea.md) に移した（当初は Step6）
- `max_budget_usd = 5.0` は据え置き（1 回の呼び出しの安全上限。根拠をコメントに書いた）。dogfood の目安は $0.5 → $1（要再測定）
- 日付付き確認記録の ID は `registry/models.yaml` の `allow` に `ids` 付きで足した（`workflow/agentflow/AGENTS.md`・`config.example.toml`）。`.env.example` は変更不要だった
