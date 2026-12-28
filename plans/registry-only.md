---
type: Plan
status: implementing-in-progress
steps:
  tests: done
  remove-copies: done
  wrap-up: paused
---

# ルートの SSOT yaml のコピーを消し、`registry/` に統一する 実装プラン

## やること

ルート直下の `ai-tools.yaml`・`repo-tools.yaml`・`repo-hooks.yaml` は、`registry/` を知らない旧 `skill-tools` のための生成コピーで、正本は `registry/` にある。このコピーと、それを作る仕組み・説明を消す。

## 読むべきファイル・実行推奨Grep

**生成の仕組みを漏れなく外すため（優先度: 高）**

- 読む: `maintenance/scripts/plugin_meta/generate/generate_registry_compat.py` — 消してよい条件が冒頭にある
- Grep: `registry.compat|compatibility copy|互換コピー|生成コピー`（`.agents/` などの隠しフォルダも含める）

**テストへの影響を確認するため（優先度: 高）**

- 読む: `maintenance/scripts/tests/test_precommit_boundary.py` の `stage_registry_change` と、それを使う 3 件
- 読む: `maintenance/scripts/precommit/__main__.py` — `umbrella_only` と、サブモジュールの遅れの検査

## 触るファイル

`tests`（コピーがあるうちに直せるもの）:

- 変更: `maintenance/scripts/tests/test_registered_cli_versions.py` — **ルートの `repo-tools.yaml` を実際に読んでいる唯一のコード**。`registry/` に向ける
- 変更: `maintenance/scripts/tests/test_precommit_boundary.py` — `registry-compat` を使わない形にする

`remove-copies`（1 コミットにまとめる）:

- 削除: `ai-tools.yaml`・`repo-tools.yaml`・`repo-hooks.yaml`（ルート）、`generate_registry_compat.py`
- 変更: `maintenance/scripts/precommit/__main__.py` — `registry-compat` のタスク
- 変更: `maintenance/scripts/justfile` — `registry-compat` のレシピと `generate` の依存
- 変更: `maintenance/scripts/tests/test_precommit_main.py` — 期待するタスク名
- 変更: `lefthook.yml` — glob の 3 行
- 変更: `.agents/protect-generated.json` — 最初のルール
- 変更: `registry/repo-hooks.yaml`・`registry/repo-templates.yaml` — コピーに触れたコメント
- 変更: `.github/workflows/umbrella-check.yml` — 冒頭のコメント
- 変更: `README.md`・`README_EN.md`・`AGENTS.md` — コピーの説明
- 変更: `maintenance/docs/` の `skill-tools-contract.md`（3 か所）・`repo-ssot-pattern.md`・`repo-layout.md`・`lefthook-automation.md`

## 決定事項・注意点／落とし穴

| 決定                                                | 理由                                                                                              |
| --------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| `tools` のプラン `registry-only` が終わってから着手 | 先に消すと、`skill-tools` の実物のカタログのテストが失敗せずに skip される                        |
| テストの修正を先に別のコミットにする                | どちらで止めても壊れない                                                                          |
| `maintenance/scripts/reorg/tables/` は変えない      | 過去の移動の記録で、今のパスを表していない                                                        |
| 文書中のパスの無い `ai-tools.yaml` などは変えない   | ファイルの呼び名で、読み込み先ではない。全部直すと、意味の変わらない差分が 100 ファイル規模になる |
| 既存の `todo_runner` を使う                         | 直す場所と内容を書き切れる変更なので、新しいワークフローは不要                                    |

- **`main` に入れる前の条件**: 使っている全端末の `skill-tools` が 0.5.3 以降であること（`skill-tools --version`）。それより古い版は、GitHub の `main` を source にするとスキルの一覧も出せなくなる。この端末は問題ない。ほかの端末は確かめなくてよいとユーザーが決めた（2026-12-29）。
- `test_precommit_boundary.py` の 3 件は、サブモジュールが遅れているときにアンブレラの生成が止まることを守るテストなので、消さない。今は `registry/repo-hooks.yaml` の変更で `registry-compat` だけを動かしている。削除後に同じ変更で動くタスクは無くなるので、止まる 2 件は `registry/ai-tools.yaml` の変更で起こす。止まらない 1 件は、この小さいテスト環境ではマーケットプレイスの生成が動かないので、`preflight` だけを実行して成功を見る。
- `test_registered_cli_versions.py` は変更前から `automation`・`claude-docker`・`issue-to-pr` の 3 件が失敗する（2026-12-29 に確認）。これ以外の失敗が無いことを合格とする。
- `tools` のプラン `registry-only` は 2026-12-29 に終わった（`skill-tools` 0.49.0・`agents-rules` 0.2.0）。着手の条件は満たしている。
- 消す前に、ルートの 3 ファイルと `registry/` の差が先頭の生成ヘッダーだけであることを確かめる。

## ルール更新ポイント

- `AGENTS.md` の「AIツール/プラグイン設定のSSOT」から、ルートの生成コピーの一文を消す。
- `maintenance/docs/skill-tools-contract.md` の探索の説明を「`registry/` だけを読む」にし、ルートのコピーが要る版（0.5.3 より前）は対象外と書く。

## 進め方

- **実行主体**: `tests` はメイン（テストの組み直しに判断が要る）。`remove-copies` は、ファイルの中の編集を `todo_runner`、ファイルの削除・検証・コミットをメイン（`todo_runner` のエージェントはシェルを使わず、ファイルを消せない）。
- 起動: アンブレラのルートで次を実行する。`<目標>` には、`remove-copies` の「変更」の一覧と、変えないものの 2 行を書く。

  ```sh
  uv run agentflow-workflows todo_runner "<目標>" --workdir . --max-iterations 6 --max-total-cost-usd 10 \
    --verify "uv run --directory maintenance/scripts --frozen --with pytest pytest -q tests/test_precommit_main.py"
  ```

- 終わったら `todo.json` と `NEXT.md` を消す。コミットに入れない。
- 検証:
  - 上の Grep で、残るのが `reorg/tables/` とプランだけになる
  - `maintenance/scripts` のテスト（`test_precommit_boundary.py` と `test_registered_cli_versions.py` は合わせて約 5 分かかるので、並列に分ける）
  - `just --justfile maintenance/scripts/justfile generate` を実行しても、ルートに 3 ファイルが戻らない
  - `skill-tools skills list`・`hooks list`・`tools list` が、この作業ツリーを source にして動く
- `tools` のポインタは、着手時に `tools` のプランの完了分へ進めておく。

## 計画との差分

- `umbrella-check.yml` のコメントにもコピーの説明があったので、触るファイルに足した。
- `todo_runner` は `lefthook.yml` の編集を権限で拒否されて止まった（`sensitive file`）。`lefthook.yml` と残りの文書・`registry/` のコメントはメインが直した。

## 報告事項

- `todo_runner` に `lefthook.yml` の編集は任せられない（権限で拒否される）。

## 完了記録

- 2026-12-29 完了。テストの修正 `87b6951`、コピーの削除 `071b939`。
- `maintenance/scripts` の全テストで、失敗は変更前からの `automation`・`claude-docker`・`issue-to-pr` の 3 件だけ。
- `generate` を実行してもルートに 3 ファイルは戻らない。`skills list`・`hooks list`・`tools list` も動いた。
