---
type: Plan Step
status: implementing-done
---

# Step 5: 方針の文書・登録・検査

## やること

更新の基準を文書にし、禁止版・例外・月次から外す依存を `registry/versions.yaml` に置く。実際の指定と突き合わせる `just versions-check` を作る。

## 計画との差分

- **完了。** `just versions-check` は 116 か所を読み、エラー 0 件、警告 1 件。`node:20` に戻すと失敗することをテストで確かめた。CI での実行は、PR を出したときに確かめる。
- **警告の 1 件は `workflow/claude-docker` の Python 3.12。** 理由の記録が無く、直すにはイメージの確認が要るので、[Step 8](08-found-issues.md) に足した。
- **例外を 2 つ足した。** Lambda の Node 24（`openrouter-site`、見直し 2027-10-31）と Python 3.14（`infra`、同 2028-12-31）。クラウドの版に合わせているもので、登録しないと毎回警告が出る。見直し日は廃止日の 6 か月前。
- **使わない版は「その系列以前すべて」で登録する形（`up_to`）にした。** 1 つずつ並べると、`>=18` のような下限や、さらに古い版を見逃す。
- **`pywinpty` は月次から外し、`pyte` は外さない。** `interactive-cli-wrapper` のテストのうち、`pywinpty` を使うものは CI（Ubuntu）で飛ばされる。`pyte` を使うものは動く。
- `latest` のように版を読み取れない指定、解析できないファイル、どこにも当たらない例外も、警告にした。

## 読むべきファイル

- 優先（手本）: [model-selection](../../maintenance/docs/model-selection.md)、`registry/models.yaml`、`maintenance/scripts/check/check_model_refs.py` とそのテスト
- 決めた基準: [03-proposal.md の「決定内容」](../dependency-refresh/03-proposal.md#決定内容)、[00-overview.md の「主要な決定事項」](00-overview.md#主要な決定事項)
- 組み込み先: `umbrella-check.yml`、`maintenance/scripts/justfile`、`check_yaml_keys.py` の `ORDERED_LISTS`
- 走査の方法: `maintenance/scripts/repo_git.py`（サブモジュールを含め、Junction を辿らない）

## 触るファイル

- `maintenance/docs/dependency-policy.md`（新規）— 基準、例外の書き方、検査、月次の手順（手順は Step 6 で埋める）
- `registry/versions.yaml`（新規）
- `maintenance/scripts/check/check_versions.py`・`maintenance/scripts/tests/test_check_versions.py`（新規）
- `maintenance/scripts/justfile`、`justfile`、`.github/workflows/umbrella-check.yml`
- `AGENTS.md`、`README.md`、`maintenance/scripts/AGENTS.md`、`maintenance/docs/repo-ssot-pattern.md`
- `README_EN.md` の `registry/` の一覧、再生成される `maintenance/docs/index.md`

## 決定事項・注意点／落とし穴

`registry/versions.yaml` に置くもの:

| 中身                               | 例                                        |
| ---------------------------------- | ----------------------------------------- |
| 基準の数値                         | 6 か月前、待機 7 日、Terraform は 2 系列  |
| 使わない版と理由                   | Node 20、Python 3.9・3.10、Terraform 1.15 |
| 例外（理由と見直し日が必須）       | `skills-site` の API の Node 22           |
| 月次のまとめ更新から外す依存と理由 | テストの無いものだけが使う依存            |

検査の結果:

| 見つけたもの                               | 扱い                |
| ------------------------------------------ | ------------------- |
| 使わない版の指定（下限が許す場合も含む）   | エラー。CI が落ちる |
| そろえるべき版の不一致、例外の見直し日切れ | 警告                |

- 終了日は検査では見ない。外部への問い合わせが要るので、Step 6 の月次レポートに任せる。
- 見る場所は、決まった形式のファイル（`mise.toml`・`package.json`・`pyproject.toml`・スクリプトのヘッダ・ワークフロー・Dockerfile・`staticwebapp.config.json`・Terraform）に絞る。本文から版らしい文字列を拾うと、誤検出が多い。
- 上流の写し（`**/output/**`）・`plans/`・`templates/`・テストのデータ・`infra/ai-logs` の VM 関連は見ない。
- `>=22` は Node 24 も 26 も許すので、下限が禁止版に当たるかだけを見る。Terraform の `required_version` の `>= 1.10.0` は、使う版を決めるものではないので対象外にする。
- 例外の見直し日は、`skills-site` の API を 2027-01-31 にする。公式の対応表に Node 24 が載ったかを見て、載っていなければ延ばす。
- 月次から外す依存の候補: `@ai-sdk/*`・`ai`・`@openrouter/ai-sdk-provider`（`aim2`・`pwq`・`pwdo`）、`@playwright/test`、`@linear/sdk`、`@cline/agents`・`zod`（`bridge`）、`langchain`・`langchain-openai`（`my-agents`）、`fastapi`（`playwright-app`）、`pywinpty`・`pyte`。最後の 2 つは、テストのある `interactive-cli-wrapper` も使うので、確かめて決める。
- `openai` と `uvicorn` は、テストのある `memo` も使うので外さない。
- `versions.yaml` は種類で分類するので、`check_yaml_keys.py` の `ORDERED_LISTS` には足さない。
- 単体スクリプトの依存に範囲を書くのは、中身を触るときだけとする。文書に書き、検査はしない。
- pre-commit には入れない。CI で足りる。
- `check_versions.py` は `umbrella-check.yml` のテストの一覧にも足す。足さないと、そのジョブではテストが走らない。

## ルール更新ポイント

- `AGENTS.md`: 「モデル選定のSSOT」の後に、依存と版の節を足す。版を足す・変える前に文書を見ること、`just versions-check` の 2 点だけを書く。SSOT yaml の一覧にも足す（`README.md` の `registry/` の説明も）。
- `repo-ssot-pattern.md`: SSOT の表に 1 行足す。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 「文書と yaml」「検査とテスト」「CI と参照」の 3 つ。
- **完了条件**: `just versions-check` がエラー無しで終わる。わざと `node:20` を戻すと失敗することをテストで確かめてある。
