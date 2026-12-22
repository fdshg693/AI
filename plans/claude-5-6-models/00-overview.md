---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-verify-ids.md](01-verify-ids.md) — 5.6 の ID を各コアで確かめ、agentflow の SDK を上げる
- [x] [02-registry-and-docs.md](02-registry-and-docs.md) — 下限の換算・`models.yaml` の再評価・選定文書の更新
- [x] [03-replace-references.md](03-replace-references.md) — 5.5 の参照を置き換える（workflow・skills・Actions）
- [ ] [04-retire-and-check.md](04-retire-and-check.md) — 5.5 を退役にし、検査を通してコミットする

# Claude Opus / Sonnet 5.6 に伴うモデル選定の見直し - 概要

## 要件

- Claude の daily を `claude-sonnet-5-6`、complex を `claude-opus-5-6` に替え、`registry/models.yaml` と全リポジトリの参照を揃える。
- OpenRouter の intelligence の尺度が変わったので、役割の下限と全採用モデルの `evaluated` も同じ尺度で取り直す。
- 完了時に `just models-check` が警告なし・終了コード 0 になる（着手前の状態も警告なし。2026-12-22 確認）。
- 検査が拾わないエイリアス指定（`sonnet`・`opus`）の場所も、5.6 に解決される状態にする。

## 調査で分かったこと（2026-12-22）

**5.6 は価格据え置きで 5.5 を上回る。** 単価は入力/出力の $/M。値は OpenRouter の Models API と `openrouter-models compare` による。

| モデル            | intelligence | 単価           | 入力単価軸・出力単価軸の Pareto         |
| ----------------- | ------------ | -------------- | --------------------------------------- |
| Sonnet 5.5 → 5.6  | 52 → 59      | 2 / 10（同じ） | 5.6 は両軸に載る                        |
| Opus 5.5 → 5.6    | 55 → 65      | 4 / 20（同じ） | 5.6 は両軸に載る                        |
| Fable 5.2（参考） | 62           | 8 / 40         | 載らない（Opus 5.6 より低く、2 倍高い） |

**intelligence の尺度が変わった。** Artificial Analysis が 2026-12-18 に Index v5.1 を公開し、平均で約 3 点下がった。v5.0.2 の値とは直接比べられない（[公式の告知](https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5-1)、[変更点の解説記事](https://pasqualepillitteri.it/en/news/44140/artificial-analysis-intelligence-index-v5-1-scores)）。`models.yaml` の評価は 12-17 で旧尺度。

| 採用モデル          | 旧 → 新     | 採用モデル    | 旧 → 新 |
| ------------------- | ----------- | ------------- | ------- |
| deepseek-v4.1-flash | 41 → 38     | gpt-6.1-terra | 51 → 47 |
| claude-haiku-5-5    | 37 → 34     | gemini-4-neon | 62 → 59 |
| kimi-k3.1-pro       | 47 → 43     | gpt-6.2-sol   | 57 → 54 |
| gemini-4-hydrogen   | 54 → 50     | gpt-6.3-astra | 64 → 61 |
| gemini-3.8-flash    | 31 → 値なし |               |         |

**新しい `google/gemini-helium`** は intelligence 55、1.5 / 7.5 で両軸の Pareto に載る。`gemini-4-hydrogen`（50）と同じ単価で上回る。

**手元の Claude Code 2.1.354** では、`opus`・`sonnet` と完全な ID の 4 通りすべてが 5.6 で動いた（`claude -p` の `modelUsage`）。一方、`.venv` の claude-agent-sdk は 0.2.134（同梱 2.1.226）で、`uv.lock` の 0.2.199 より古い。PyPI の最新は 0.2.201。

**5.5 の ID を退役にすると 35 件が検査に当たる**（SSOT のコピーで試算。接尾辞付きとドット区切りも含む広いパターン）。本プランで使う完全一致のパターンなら 31 件。置き換える箇所と、記録として残す箇所が混ざっている。

**検査に出ない古い指定がある。** `workflow/claude-docker/Dockerfile` は claude-agent-sdk を 0.2.134 に固定し、`claude-docker` と `issue-to-pr` の設定例はエイリアスで指定している。この SDK では `sonnet` が退役済みの Sonnet 5 に解決された記録がある（`workflow/agentflow/AGENTS.md`。コンテナでは未確認）。

5.6 の API の変更点（effort の既定、データ保持、思考の無効化）の出典は、claude-api スキルの移行ガイドと[公式の移行ガイド](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide.md)。

## 実装ステップ

1. [01-verify-ids.md](01-verify-ids.md) — ID の実機確認と SDK の更新
2. [02-registry-and-docs.md](02-registry-and-docs.md) — SSOT と選定文書の更新（5.5 はまだ退役にしない）
3. [03-replace-references.md](03-replace-references.md) — 参照の置き換え
4. [04-retire-and-check.md](04-retire-and-check.md) — 退役・検査・コミット

## 主要な決定事項

| 決定                                                                                                                                                                                                       | 理由                                                                                                                                                                                                                                                         |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Claude の complex は `claude-opus-5-6` にする（2026-12-22 ユーザー決定）                                                                                                                                   | Sonnet 5.6（59）も complex の下限を満たし、価格は半分。ただし計画・設計は呼び出しが少なく失敗の手戻りが大きいので、6 点高い Opus を採る。Sonnet 5.6 の `roles` は `daily` だけにする。「下限を満たす最安」の規則から外れるので、理由を SSOT と選定文書に書く |
| `claude-docker` と `issue-to-pr` も SDK を上げ、設定例を完全な ID にする                                                                                                                                   | エイリアスの解決先は同梱の Claude Code の版で変わり、検査でも気づけない。agentflow と方針を揃える                                                                                                                                                            |
| 下限を一律 3 点下げる（simple 32 / daily 42 / complex 55。2026-12-22 ユーザー決定）                                                                                                                        | 要求水準は変えず、v5.1 の平均の下げ幅だけ換算する。据え置くと、性能の変わっていない haiku（34）と kimi（43）が下限割れになる                                                                                                                                 |
| Claude の Sonnet / Opus は 5.5 と併記せず 5.6 に置き換える                                                                                                                                                 | 同じ価格で上回るので、5.5 を選ぶ理由が無い                                                                                                                                                                                                                   |
| `gemini-helium` を `daily`・`complex` に足し、surface は OpenRouter だけにする                                                                                                                             | 換算後の complex の最安になる。載せないと次の月次レポートが入れ替え候補として issue を立てる                                                                                                                                                                 |
| `gemini-4-hydrogen` と `gemini-4-neon` は残す                                                                                                                                                              | agy で helium が動くか未確認。neon は helium（下限ちょうど）より 4 点高い complex として残す                                                                                                                                                                 |
| `claude-fable-5-2` は引き続き既定にしない                                                                                                                                                                  | Opus 5.6 より指標が低く、2 倍高い                                                                                                                                                                                                                            |
| 退役は完全一致の `claude-opus-5-5`・`claude-sonnet-5-5`、OpenRouter の `anthropic/claude-opus-5.5`・`anthropic/claude-sonnet-5.5`、Cursor の `claude-opus-5-5-high`、Copilot の `claude-sonnet-5.5` にする | Cursor と Copilot も Step 1 で 5.6 の ID を確認できた。完全一致にして、記録にある別の ID を巻き込まない                                                                                                                                                      |

## 変更/新規ファイル一覧

- アンブレラ: `registry/models.yaml`、`maintenance/docs/model-selection.md`、`maintenance/scripts/tests/test_check_model_refs.py`、`.github/workflows/claude-issue-triage.yml`、`uv.lock`、サブモジュールのポインタ
- `workflow/`: `agentflow/pyproject.toml`、`agentflow/config.example.toml`、`agentflow/AGENTS.md`、`docs/coding-conventions.md`、`.claude/skills/agentflow-dogfood/references/findings-template.md`、`agentflow/dogfood/backlog.md`、`agentflow/dogfood/model-comparison.md`（1 行追記）、`claude-docker/Dockerfile`、`claude-docker/claude_docker/container.py`、`claude-docker/config.example.toml`、`issue-to-pr/config.example.toml`、`issue-to-pr/tests/test_config.py`
- `skills/`: `plugins/cc-knowledge/skills/` の `claude-code-debugging/logs-and-settings.md`、`claude-settings/settings.md`、`writing-subagents/subagent.md`、`writing-hooks/hooks.md`と、各スキルの `SKILL.md`（バージョン）

対象外: 上流ドキュメントのミラー（`**/output/**`）、テストのダミー ID、過去の findings、haiku・Codex・Cline・埋め込みのモデルの入れ替え。

## ルール更新ポイント

- `maintenance/docs/model-selection.md`（Step 2）: 指標の版が変わったときの下限の換算手順、エイリアスと完全な ID の使い分け

## 進め方

- **着手条件**: なし。ユーザーの決定とプランレビューの指摘は反映済みで、初版は `snapshot/` に凍結してある。
- **TODO化**: ステップごとに 1 TODO。Step 2〜4 は同じ回で終える（途中で止めると、SSOT と参照がずれたまま残る）。
