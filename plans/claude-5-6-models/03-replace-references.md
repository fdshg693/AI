---
type: Plan Step
status: implementing-done
---

# Step 3: 5.5 の参照を置き換える

## やること

推奨・設定例として書かれた 5.5 の ID を 5.6 に替え、SDK 経由のエイリアス指定を完全な ID にする。日付付きの記録は書き換えない。

## 読むべきファイル・実行推奨Grep

- **対象の洗い出し（優先度: 高）**: Step 4 の `retired` を足した `models.yaml` のコピーを作業用フォルダに置き、`check_model_refs` に `--config` と `--warn-only` で渡すと全件が出る。未登録の警告は ID ごとに 3 か所しか例を出さないので使えない。「Opus 5.5」のような表記は `rg -n --hidden -i '(opus|sonnet)[- ]5[-.]5' -g '!.git' -g '!**/output/**'` で探す（`--hidden` が無いと `.github/`・`.claude/` を見落とす）
- **サブモジュールの手順（優先度: 高）**: `maintenance/docs/repo-layout.md`「サブモジュール」、`maintenance/docs/branch-and-pr-workflow.md`
- **スキルのバージョン（優先度: 中）**: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md`

## 触るファイル

置き換える:

- `.github/workflows/claude-issue-triage.yml` — `--model claude-sonnet-5-6`
- `workflow/agentflow/config.example.toml` — `[models.sonnet]`・`[models.opus]` の `id`、コメントの例。`[models.fable]` の `note` も直す（今の「opus でも難しい作業に使う」は、Opus 5.6 の方が指標が高く安いので成り立たない。planner に見せる説明なので誤誘導になる）。`effort` は足さない（Step 1）
- `workflow/claude-docker/config.example.toml`・`workflow/issue-to-pr/config.example.toml` — `haiku`・`sonnet`・`opus` の `id` を完全な ID にする（`fable` は SSOT に無いのでエイリアスのまま）
- `workflow/issue-to-pr/tests/test_config.py` — 設定例の既定モデルの ID を直書きしている 1 行
- `workflow/agentflow/dogfood/model-comparison.md` — 冒頭に「5.6 では未測定」と 1 行足す（表の ID は記録なので替えない）
- `workflow/agentflow/AGENTS.md` — ID の一覧と、SDK の版・確認日の記録
- `workflow/docs/coding-conventions.md` — 本文と設定例の ID
- `workflow/.claude/skills/agentflow-dogfood/references/findings-template.md` — 記入例
- `workflow/agentflow/dogfood/backlog.md` — 現在の課題の説明として読めるように直す
- `skills/plugins/cc-knowledge/skills/claude-code-debugging/logs-and-settings.md`、同 `claude-settings/settings.md` — 設定例。「無効化できないモデル」の説明に 5.6 を足す
- `skills/plugins/cc-knowledge/skills/writing-subagents/subagent.md`、同 `writing-hooks/hooks.md` — ID の例
- 変更したスキルの `SKILL.md` — `meta.version`

残す（Step 4 で `allow` に入れる）:

- `agent-compat/docs/differences/*.md` の `generated.by`（6 件）
- `workflow/agentflow/dogfood/model-comparison.md` — 12-18 の比較の記録
- `skills/plugins/cc-knowledge/skills/claude-logs-investigate/log-format.md` — ログの実例

## 決定事項・注意点／落とし穴

- **`generated.by` は書き換えない。** 文書を作ったモデルの記録で、推奨ではない。
- **`model-comparison.md` の結論は Sonnet 5.5 のもの。** 5.6 での再測定は本プランに含めない。
- **Cursor の `claude-opus-5-5-high`** は `claude-opus-5-6-high` に替える（Step 1 で確認済み。`agentflow/config.example.toml` のコメント）。
- **issue triage は `main` に入るまで本番で確かめられない。** 5.6 は既定の effort が下がるので、マージ後の最初の実行で結果を見る。
- **手元の `config.toml` は gitignore 済みで、example を直しても変わらない。** `claude-docker`・`issue-to-pr` を使っている端末では各自の更新が要る。完了報告で伝える。

## 実行中に判明した変更

- **`issue-to-pr/tests/test_config.py` も直した。** 設定例を読み、既定モデルの ID が `sonnet` であることを確かめていた。
- **思考を無効化できないことは、Opus 5.6・Sonnet 5.6 の公式の移行ガイドで確認した**（2026-12-22）。
- **5.5 の参照の残りは 8 ファイル・9 件。** 退役を足したコピーで確かめ、すべて「残す」のもの。`workflow/agentflow/AGENTS.md` には残っていない。
- **テストの失敗は Step 1 に書いた既存の件数と同じ**（agentflow 19 件・issue-to-pr 1 件）。claude-docker は通る（Docker を使う 3 件はスキップ）。

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md`: claude コアの確認記録（SDK・同梱の Claude Code・ID・日付）

## 進め方

- **実行主体**: メインエージェント。1 か所ごとの判断が要り、量も少ないので委任しない。
- **TODO化**: リポジトリごとに 1 項目（アンブレラ・workflow・skills）。`workflow` は agentflow・claude-docker・issue-to-pr のテストも実行する。残した記録があるので、未登録の警告は Step 4 まで消えない。
