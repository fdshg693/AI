---
type: Plan Step
status: implementing-done
---

# Step 1: タグと Budget を規約に合わせる

> [00-overview.md](00-overview.md) の続き。state の置き場所はまだ変えない。

## やること

1. 下の「触るファイル」を直し、`terraform fmt -check` と `terraform validate` を通す。
2. `terraform plan -out=<scratchpad のパス>` で差分を保存し、[plan で出てよい差分](#plan-で出てよい差分)だけであることを確かめる。
3. 差分の要約と `Repo`・`RepoPath` の値を見せて、ユーザーの確認を取る。
4. 保存した plan を apply し、もう一度 plan して「No changes」になることを確かめる。保存した plan は消す。
5. [apply 後の確認](#apply-後の確認)を行い、コミットする。

## 読むべきファイル・実行推奨Grep

**規約を確認するため（優先度: 高）**

- 読む: `temp/aws-conventions/tagging.md` の「値の決め方」「Terraform での付け方」「コスト配分タグ」「タグの確かめ方」

**揃える書き方を確認するため（優先度: 高）**

- 読む: `infra/skill-tools-telemetry/terraform/provider.tf`・`budget.tf` — `default_tags` と `RepoPath` での絞り込みの書き方
- 読む: `infra/AGENTS.md` の「AWS の共通規約」、`infra/skill-tools-telemetry/README.md` の「認証」 — 文書の書き方

**消し残しを確認するため（優先度: 中）**

- Grep: `manage_cost_allocation_tag|cost_tag_key|Project = openrouter-site`（`site/openrouter-site/`） — 変数・コメント・README に残る古い説明

## 触るファイル

### 変更

- `site/openrouter-site/infra/versions.tf` — `default_tags` に `Repo`・`RepoPath` を足す
- `site/openrouter-site/infra/budget.tf` — `aws_ce_cost_allocation_tag.project` を `removed` ブロック（`destroy = false`）に置き換え、`cost_filter` を `RepoPath` に変え、`depends_on` を外す。コメントも直す
- `site/openrouter-site/infra/variables.tf` — `manage_cost_allocation_tag` を消し、`budget_limit_usd` の説明を直す
- `site/openrouter-site/infra/README.md` — 構成表の `budget.tf` の行、認証を付けない理由
- `site/AGENTS.md` — 「AWS の共通規約」節

## 決定事項・注意点／落とし穴

| 決定                                                                              | 理由                                                                                                  |
| --------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| `Repo`・`RepoPath` は文字列リテラルで書く                                         | 規約の指定。grep だけで値が分かるようにする                                                           |
| `removed` ブロックは Step 1 の間だけ置き、Step 2 で消す                           | apply で state から外れた後は役目が無い                                                               |
| `removed` の `from` は `[0]` を付けず `aws_ce_cost_allocation_tag.project` と書く | `from` にはインスタンスキーを書けない。`count` 付きのリソースも丸ごと外れる（試した plan で確認済み） |

- **コスト配分タグが「destroy」と出たら apply しない。** 期待する表示は「will no longer be managed by Terraform, but will not be destroyed」。
- `site/**` の変更を `main` に push すると、`openrouter-site.yml` がサイトを再デプロイする。中身は同じなので害は無い。

### plan で出てよい差分

2026-12-19 に 1.15.8 と 1.17.0 で試した結果（どちらも同じ。0 to add, 12 to change, 0 to destroy）。これ以外が出たら止めて調べる。

| 対象                                                                                     | 差分                                                                                   |
| ---------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| S3 バケット・CloudFront・Lambda・ロググループ・IAM ロール 3 つ                           | `tags_all` に 2 つ増えるだけ                                                           |
| `aws_budgets_budget.monthly`                                                             | `tags_all` と `cost_filter`                                                            |
| `aws_ce_cost_allocation_tag.project[0]`                                                  | 管理から外れるだけ（forget）                                                           |
| `aws_s3_bucket_policy.site`、`aws_iam_role_policy` の `deploy`・`refresher`・`scheduler` | `policy` が「known after apply」。参照先のタグが変わるため計算し直すだけで、中身は同じ |

### apply 後の確認

- 規約の「タグの確かめ方」の問い合わせ（`ap-northeast-1` と、グローバルなリソース用の `us-east-1`）と、IAM ロール 3 つの `list-role-tags` で、`RepoPath` が付いている。
- `aws ce list-cost-allocation-tags --status Active` に `Project` と `RepoPath` の両方が残っている（1 回 $0.01 程度かかる API なので、繰り返さない）。
- 公開 URL と `/data/models.json` が 200 を返す。
- `just openrouter-site-refresh` が成功する（IAM ポリシーの更新後も Lambda が S3 に書けることの確認）。

## ルール更新ポイント

- `site/AGENTS.md` に「AWS の共通規約」節を足す: 規約の場所、`Repo`・`RepoPath` の値、`aws_ce_cost_allocation_tag` を作らないこと、state は共有バケットに置くこと、機密情報を書かないこと、apply・destroy・state の移行の前に確認を取ること

## 進め方

- **実行主体**: メインのエージェント。apply の前で止まってユーザーの確認を待つ。
- **TODO化**: 「コードと文書の変更＋plan」「確認と apply」「apply 後の確認とコミット」の 3 項目。コミットは apply が成功してから 1 つにまとめる。

## 計画との差分

差分なし。apply の結果は 0 added, 8 changed, 0 destroyed（plan の 12 件のうちポリシー 4 件は、計算し直した中身が同じで更新されなかった）。apply 後の plan は「No changes」で、「apply 後の確認」もすべて通った。
