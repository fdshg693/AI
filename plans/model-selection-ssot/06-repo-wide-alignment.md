---
type: Plan Step
status: planning-breakdown
---

# Step 6: リポジトリ全体のモデル参照を SSOT に揃える

## やること

Step3 の `just models-check` を全走査で実行し、退役 ID（エラー）と未登録 ID（警告）を 1 件ずつ「SSOT の採用モデルに置き換える」「`allow` に理由付きで足す」「SSOT に正式に足す」のいずれかで潰す。最終的に `models-check` をエラーも警告もない状態にし、CI の警告をエラーに上げるかを決める。

対象（Step1 の棚卸しで確認済み。詳細は [progress/01-research-results.md](progress/01-research-results.md) の「リポジトリ内の現状」）:

- `tools/llm/aim/models.json.example`（`z-ai/glm-5.3-flash`・`google/gemini-3.8-flash`）・`tools/llm/aim2/models.json.example`（`z-ai/glm-5.3-flash`・接頭辞なしの `gemini-2.5-flash`・`gpt-4o-mini`。プロバイダ直か OpenRouter かを README で確かめてから置き換える）
- `tools/browser/pwq/models.json.example`・`tools/browser/pwdo/models.json.example`（`google/gemini-2.5-flash` は OpenRouter から削除済み。`-lite`・`gpt-5-nano|mini` も。ブラウザ操作なので置き換え先は画像入力に対応するものを選ぶ。README の単価記述も）
- `.github/workflows/claude-issue-triage.yml`（`--model claude-sonnet-5` → `claude-sonnet-5-5`）、`codex-issue-triage.yml`、`gaw-issue-triage.md`（`gpt-5.6-luna`。コンパイル後の `.lock.yml` は再生成）、`pr-agent.yml` と `.pr_agent.toml`（`gpt-5.6-luna`）
- `workflow/playwright-app/.env.example`（`gpt-5.6-luna`）
- テストの fixture（tools/openrouter・tools/llm に多い）は `allow` 候補
- `workflow/issue-to-pr/`・`workflow/claude-docker/`・`workflow/automation/` の `config.example.*`
- スキル・ドキュメント本文のモデル例（`skills/**/SKILL.md` などミラー以外。`templates/core/plans/guides/claude-code-execution.md` など）
- `workflow/agentflow/src/agentflow/cores/copilot_cli/testdata/*.jsonl`（`claude-haiku-4.5`。録画した CLI 出力なので `**/testdata/**` を `allow` に足す候補）
- Step4 から持ち越し: ANTHROPIC_API_KEY のある端末で `agentflow minimal_agent`（既定の `sonnet`）を 1 回実行し、`result.json` の `model` でエイリアスの解決先（`claude-sonnet-5-5` など）を確かめて SSOT の claude surface に `verified_at` を書く。`haiku`・`opus` も同様。あわせて `sonnet` が 1M コンテキストで動くこと（`[1m]` を消した前提）を確かめる

## 読むべきファイル

- 優先: Step3 の検査結果、`registry/models.yaml`
- 置き換え先ごとの指定方法: Step1 の調査結果（ツールごとの指定 ID）、`tools/llm/aim2/README.md`・`tools/browser/pwq/README.md`（モデル選びの説明）
- GitHub Agentic Workflows の再コンパイル手順: `.github/workflows/justfile`（`compile`）
- スキル本文を変えるとき: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md`（`meta.version` のバンプ）

## 触るファイル

- 変更 上記の example・workflow・スキル本文（検査結果で確定）
- 変更 `registry/models.yaml` — `allow` の追加
- 変更 `maintenance/scripts/precommit/__main__.py` — 退役 ID を潰し終えたら、`check.check_model_refs` を `--staged`（Step3 で実装済み。コミット元の staged ファイルの退役 ID だけを見る）で呼ぶ `Task` を登録する
- 変更 `maintenance/docs/lefthook-automation.md` — 上のジョブ
- 変更 `.github/workflows/umbrella-check.yml` — `check_model_refs` の step から `--warn-only` を外して退役 ID をエラーに上げる。未登録 ID は今のスクリプトでは常に警告なので、エラーにするならオプションを足す

## 決定事項・注意点／落とし穴

- `models.json` など gitignore 済みの実体は書き換えない（example だけ。利用者への周知はコミット本文で）。
- example の既定モデルの変更は、ツールのテストが example を読むなら壊れうる。各ツールのテストを回す（`maintenance/scripts/check/run_workspace_tests.py` か各ツールの just）。
- 価格の記述（「$0.10/M 入力」など）は陳腐化の元。example や README には単価を書かず、SSOT と openrouter-site を指す。
- スキル本文の変更は `meta.version` のバンプが要る。上流ミラー（`output/`）は直さない。
- 変更がサブモジュールをまたぐので、サブモジュールごとにコミット → アンブレラでまとめてポインタ更新。
- 件数が多ければ、サブモジュール単位でコミットを分ける（1 サブモジュール = 1 コミット）。

## ルール更新ポイント

- 各ツールの `AGENTS.md`/README でモデルを選ぶ説明がある場合: 「既定は `registry/models.yaml` の役割に従う」と 1 行で指す（単価は書かない）

## 進め方

- **実行主体**: 検査結果をサブモジュール単位に分け、置き換え作業は general-purpose サブエージェントにサブモジュールごとに並行委任してよい（書き込み先が重ならないため）。`allow` に入れるか置き換えるかの判断はメイン。
- **TODO化**: サブモジュールごとに 1 TODO・1 コミット、最後にアンブレラのポインタ更新と CI の扱いで 1 TODO。

## 実行中に判明した変更

- Step1 の棚卸しで対象一覧を具体化した（aim / aim2 / pwq / pwdo の実際の ID、`.pr_agent.toml`・playwright-app の追加）
- Step3 完了時点（2026-12-17）の検査結果（`allow` 適用後）: 退役 33 ファイル 52 件・未登録 ID 40 種ほど。`allow` には `plans/**` とテスト（`**/tests/**`・`**/test_*.py`・`**/test-*.mjs`）を入れ済み。`--staged` は実装済みで、pre-commit への登録と CI のエラー化がこのステップに残る
- Step4 で実機確認ができなかった（API キーが無い端末）ため、minimal_agent の実行確認と `verified_at` の記入を「やること」に移した。testdata の allow 候補も追加
