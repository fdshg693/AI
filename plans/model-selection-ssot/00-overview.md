---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-research-cost-performance.md](01-research-cost-performance.md) — 現時点のコストパフォーマンス評価と、コアごとに使えるモデル ID の調査
- [x] [02-model-ssot.md](02-model-ssot.md) — モデル選定基準の SSOT（`registry/models.yaml`）と規約ドキュメント
- [x] [03-drift-check.md](03-drift-check.md) — SSOT と食い違うモデル参照を検出する検査（just・pre-commit・CI）
- [x] [04-agentflow-config.md](04-agentflow-config.md) — agentflow の設定サンプル・既定値・ドッグフード用の推奨設定を SSOT に揃える
- [x] [05-dogfood-cleanup.md](05-dogfood-cleanup.md) — 古いモデルで取った dogfood findings の選別と削除
- [ ] [07-periodic-refresh.md](07-periodic-refresh.md) — SSOT を定期的に最新化する仕組み（月次の再評価レポート）

# モデル選定基準の SSOT 化と agentflow 設定の刷新 - 概要

## 要件

- `workflow/agentflow` の設定サンプル（`config.example.toml`）と既定値（`models.default` など）を、現行モデルの中でコストパフォーマンスに優れたものに更新し、このリポジトリでの実運用・ドッグフード用の推奨設定を明示する。
- コストパフォーマンスは `site/openrouter-site` と同じ手段（`tools/openrouter/src/core` の価格＝worst-case の per-M 単価 × Artificial Analysis の intelligence、Pareto フロンティア）で算出する。独自の算出ロジックを新たに書かない。
- 古いモデルで取った `workflow/agentflow/dogfood/findings` のうち、結論が現行モデルでは参考にならない・ミスリードになるものは削除する。
- リポジトリ全体で使うモデルの基準を 1 つの SSOT にまとめ、SSOT と食い違うモデル参照を検出・修正できるようにし、SSOT 自体も定期的に再評価して陳腐化を防ぐ。

## 実装ステップ

1. [01-research-cost-performance.md](01-research-cost-performance.md) — `openrouter-models compare --json` で現時点の Pareto を取り、各コア（claude / codex / cursor / copilot / copilot_cli / cline / agy）で実際に指定できる ID・課金形態を調べ、役割ごとの採用モデルを決める
2. [02-model-ssot.md](02-model-ssot.md) — `registry/models.yaml`（SSOT）と `maintenance/docs/model-selection.md`（選定基準の規約）を作る
3. [03-drift-check.md](03-drift-check.md) — `maintenance/scripts/check/check_model_refs.py` と just レシピ・pre-commit（staged の退役 ID だけ）・CI（全走査）を足す
4. [04-agentflow-config.md](04-agentflow-config.md) — agentflow の `config.example.toml`・テスト以外のドキュメント・dogfood スキルの既定モデルを SSOT に揃える
5. [05-dogfood-cleanup.md](05-dogfood-cleanup.md) — findings を基準で選別して削除し、backlog のリンクを直す
6. （欠番）リポジトリ全体のモデル参照の置き換えは別プラン [model-refs-replacement](../model-refs-replacement/rough/01-initial-idea.md) に移した
7. [07-periodic-refresh.md](07-periodic-refresh.md) — 月次で Pareto を取り直して SSOT との差分を issue に出す GitHub Actions と、更新手順

順序は Step1 → 2 → 3 → 4/5（4 と 5 は互いに独立。どちらも Step3 の `allow` と検査を前提にする）→ 7。Step3 では検査を just・CI（警告のみ）まで入れ、pre-commit への登録と CI のエラー化は、退役 ID を潰し終えてから model-refs-replacement で行う（先に入れると退役 ID の残るファイルのコミットが止まる）。

## 主要な決定事項

| 決定                                                                                                                                                                                                                                | 理由                                                                                                                                                                        |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| SSOT は `registry/models.yaml`。生成ではなく**検査の入力**として使う（`local-configs.yaml` と同じ扱い）                                                                                                                             | モデル ID は TOML・JSON・YAML（GitHub Actions）・Markdown に散らばり、書式ごとの生成器を持つと保守が重い。実 ID の一致だけ検査すれば陳腐化は防げる（[[repo-ssot-pattern]]） |
| コスパの算出は `openrouter-models compare --json`（tools/openrouter の core）の出力をそのまま使う                                                                                                                                   | 要件どおり openrouter-site と同じ手段に揃え、算出ロジックを二重に持たない                                                                                                   |
| 採用基準は「役割（simple / daily / complex / long-context）ごとの intelligence 下限を満たす Pareto 上で最安」                                                                                                                       | 役割ごとに必要な性能の床を決めれば、その中の最安は機械的に決まり、定期更新でも同じ手順で再判定できる                                                                        |
| サブスクリプション課金のコア（Claude Code ログイン・Codex ログイン・Copilot・ClinePass）も OpenRouter の単価を共通の物差しにする                                                                                                    | 実費は契約形態で変わるが、モデル間の相対比較には同一の物差しが要る。実費の差は SSOT の `note` に書く                                                                        |
| Claude コアは原則エイリアス（`haiku` / `sonnet` / `opus` / `fable`）を使い、API に直接渡す場所（GitHub Actions 等）は SSOT のフル ID を使う                                                                                         | エイリアスは CLI が最新に解決するので陳腐化しにくい。解決後の実 ID は agentflow のログ（`result.json` の `model`）に残る。フル ID しか受けない場所だけ SSOT で揃える        |
| 検査は「退役 ID はエラー、未登録 ID は警告、SSOT の見直し期限切れは警告」。上流ドキュメントのミラー（`skills/**/output/**`）・ロックファイルは走査しない。テスト・日付付きの検証記録は SSOT の `allow` で除外する                   | ミラーは上流の記述で直せない。テストの ID はダミーで、検証記録は当時の事実なので書き換えるとかえって誤りになる                                                              |
| 依頼の「フォールバックの値」は agentflow では `config.example.toml` の `models.default`（と各コア例の ID）を指す。ソースにモデル ID の直書きは無い（プラン作成時に確認。`config.py` の `normalize_model` は設定の既定に落ちるだけ） | 直す場所をサンプルに絞り、コードの変更を不要にする                                                                                                                          |
| OpenRouter に載らない ID（ClinePass・Copilot の名前・cursor・agy・Claude エイリアスの解決先）は、定期更新では「SSOT の `surfaces` に確認日を持たせ、期限切れを警告する」で扱う。自動検知はしない                                    | これらはログインやキーが要る API でしか確かめられず、Actions にシークレットを置かない方針と両立しないため。手元で確かめる手順を doc に書く                                  |
| findings は「結論がモデルの能力に依存するもの」を削除し、ワークフローの仕組みの事実だけを述べるものは残して実 ID を明記する                                                                                                         | ユーザーの指示（ミスリードなら消す）に従いつつ、backlog の「済」から辿る根拠を不要に失わない。判断は Step5 で 1 件ずつ                                                      |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `registry/models.yaml`
- `maintenance/docs/model-selection.md`
- `maintenance/scripts/check/check_model_refs.py`（＋テスト）
- `maintenance/scripts/check/model_refresh_report.py`（＋テスト）
- `.github/workflows/model-refresh.yml`

### 変更

- `maintenance/docs/repo-ssot-pattern.md`・`maintenance/docs/index.md`・`maintenance/docs/lefthook-automation.md`・`maintenance/scripts/justfile`・`justfile`（ルート。転送レシピ）・`maintenance/scripts/precommit/__main__.py`・`.github/workflows/umbrella-check.yml`
- `workflow/.links.yaml`（`_umbrella/registry` の Junction）
- `AGENTS.md`（アンブレラ）
- `workflow/agentflow/config.example.toml`・`workflow/agentflow/AGENTS.md`・`workflow/.claude/skills/agentflow-dogfood/`（SKILL.md・references）
- `workflow/agentflow/dogfood/findings/*`（削除を含む）・`workflow/agentflow/dogfood/backlog.md`
- （検査で検出されたファイル群の置き換えは model-refs-replacement に移した）

## ルール更新ポイント

- `AGENTS.md`（アンブレラ, Step2）: 「モデル選定の SSOT」節を足す（モデル ID を書く前に `registry/models.yaml` を見る、変えたら `just models-check`）
- `maintenance/docs/model-selection.md`（Step2 新規・Step7 で更新手順を追記）: 選定基準・役割・SSOT の書き方・検査・定期更新
- `maintenance/docs/repo-ssot-pattern.md`（Step2）: 「現在のSSOT」表に `models.yaml` を足す
- `workflow/agentflow/AGENTS.md`（Step4）: 設定サンプルのモデルは SSOT に従うこと、推奨構成の所在
- `workflow/.claude/skills/agentflow-dogfood/SKILL.md`（Step4・5）: 既定モデルを SSOT の dogfood 用に、findings に実 ID と SSOT の版（`reviewed_at`）を書くこと

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 TODO にする。各ステップの実行主体・TODO 粒度は各ステップファイルの「進め方」節に書く。
- サブモジュール（`workflow/`・`tools/`）の変更は、サブモジュールの中でコミットしてからアンブレラでポインタを更新する 2 段階で行う（`maintenance/plugin/skills/committing/SKILL.md`）。

## 実行中に判明した変更

- Step6（リポジトリ全体のモデル参照を SSOT に揃える）は、同じ範囲を詳しく扱うラフプラン [model-refs-replacement](../model-refs-replacement/rough/01-initial-idea.md) と重なり大作業になるため、このプランから外した（2026-12-17）。Step6 の対象一覧・Step4 から持ち越した実機確認・pre-commit 登録と CI のエラー化は、そちらのラフプランに移した。ステップ番号は振り直さず 6 を欠番にした。あちらに `00-overview.md` ができるまでは `depends_on`/`blocks` を張れないため、リンクだけで結ぶ
