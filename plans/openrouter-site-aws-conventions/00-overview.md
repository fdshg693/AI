---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-tags-and-budget.md](01-tags-and-budget.md) — タグを足し、Budget の絞り込みを `RepoPath` に変え、コスト配分タグを管理から外す
- [x] [02-shared-state.md](02-shared-state.md) — state を共有 state バケットへ移す
- [ ] [03-remove-old-state-bucket.md](03-remove-old-state-bucket.md) — 古い state バケットと `bootstrap/` を消し、完了を確認する

# openrouter-site の AWS 構成を共通規約に合わせる 実装プラン - 概要

> ラフプラン: [rough/01-initial-idea.md](rough/01-initial-idea.md)。規約の入口は `temp/aws-conventions/README.md`（aws-study の `external/` へのシンボリックリンク。gitignore 済みなので、無い端末では `ln -s <aws-study のパス>/external temp/aws-conventions` で張る）。

## 要件

- `site/openrouter-site/infra/` を、aws-study の AWS 共通規約（タグ・コスト配分タグ・state の置き場所・機密情報）に合わせる。
- 公開サイト・6 時間ごとの更新・GitHub Actions からのデプロイを止めない。AWS のリソースを作り直さない。
- 以後の作業でも規約が参照されるように、`site/AGENTS.md` に規約の場所と値を書く。

対象はこの 1 か所だけ。このリポジトリでほかに AWS のリソースを持つのは `infra/skill-tools-telemetry/` で、最初から規約に合わせてある。

## 実装ステップ

1. [01-tags-and-budget.md](01-tags-and-budget.md) — コードを直して plan を確かめ、ユーザーの確認後に apply する
2. [02-shared-state.md](02-shared-state.md) — state を退避し、ユーザーの確認後に移す。plan が「No changes」になることを確かめる
3. [03-remove-old-state-bucket.md](03-remove-old-state-bucket.md) — ユーザーの確認後に古いバケットを消し、規約の「完了の確認」を行う

順番は入れ替えない。1 と 2 を分けるのは、移行後の plan を「No changes」で判定できるようにするため。

## 現状（2026-12-19 に読み取りだけで確認）

- 本体と `bootstrap/` の `terraform plan` は、どちらも「No changes」。コードと AWS の状態は一致している。
- Step 1 相当の変更を作業用のコピーに当てた plan は、すべて in-place の更新で、作り直しと削除は 0 件だった（0 to add, 12 to change, 0 to destroy。内訳は [Step 1](01-tags-and-budget.md#plan-で出てよい差分)）。
- `RepoPath` と `Project` は、どちらもコスト配分タグとして有効。
- `Project` は別のプロジェクトの予算 `quick-share-dev-monthly-cost` も絞り込みに使っている。
- 共有 state バケットには今の認証情報で届く。`AI-site/` の key はまだ無い。
- 古い state バケットの中身は `openrouter-site/terraform.tfstate` とそのロックの旧版だけ。
- `bootstrap/terraform.tfstate` はこの Mac にある。**Step 3 はこの Mac で行う。**

## 主要な決定事項

| 決定                                                                                                       | 理由                                                                                                                                                                               |
| ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Project` のコスト配分タグは、`removed` ブロック（`destroy = false`）で state からだけ外し、有効のまま残す | 普通に消すとアカウント全体で無効に戻り、`quick-share-dev-monthly-cost` が費用を数えられなくなる                                                                                    |
| `Repo = "AI-site"`、`RepoPath = "AI-site/openrouter-site"`                                                 | 規約はコードを持つ GitHub リポジトリの名前を使う。稼働中の `AI-infra/skill-tools-telemetry` と同じ基準。後から変えると費用の行が分かれるので、Step 1 の apply 前の確認で値も見せる |
| Budget は `RepoPath` で絞る。切り替えた月の数え漏れは許容する                                              | タグを付ける前の費用は数えられず、反映にも最大 24 時間かかるが、月 $0.01 の規模                                                                                                    |
| 既存のタグ `Project`・`ManagedBy` は値も含めて変えない                                                     | 規約が残すよう求めている                                                                                                                                                           |
| 公開サイトに認証を付けず、理由を README に書く                                                             | 公開情報だけの静的サイト。認証は規約でも「推奨」                                                                                                                                   |
| ロググループ・Scheduler・ドメインは変えない                                                                | ロググループは Terraform 管理で保持期間付き。Scheduler は規約でも「対処しない」。独自ドメインは使っていない                                                                        |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照。パスはアンブレラのルートから）

### 新規

- `site/openrouter-site/infra/backend.tf`
- `site/openrouter-site/infra/backend/prod.hcl`

### 変更

- `site/openrouter-site/infra/versions.tf`・`budget.tf`・`variables.tf`・`README.md`・`.gitignore`
- `site/openrouter-site/AGENTS.md`
- `site/AGENTS.md`
- `justfile`
- `registry/local-configs.yaml`

### 削除

- `site/openrouter-site/infra/backend.hcl.example`
- `site/openrouter-site/infra/bootstrap/`

`.github/workflows/openrouter-site.yml` と `site/openrouter-site/scripts/deploy.sh` は state を読まないので変えない。

## ルール更新ポイント

- `site/AGENTS.md`（Step 1）: 「AWS の共通規約」節を足す。書き方は `infra/AGENTS.md` の同名の節に揃える
- `site/openrouter-site/AGENTS.md`（Step 2）: `backend.hcl` を gitignore する記述を、今の backend の形に直す

## 進め方

- **確認**: apply・state の移行・バケットの削除は、それぞれ直前に plan や対象を見せてユーザーの確認を取る。1 回の確認をほかの操作に使い回さない。`main` への PR とマージもユーザーの承認を取る。
- **Terraform の版**: `mise exec -- terraform` を使い、`mise.toml` の pin（1.15.8）に揃える。この Mac の素の `terraform` は 1.17.0 に解決される。
- **機密情報**: アカウント ID・ARN・実バケット名・メールアドレスを、コード・プラン・progress・コミットメッセージに書かない。
- **並行作業**: 3 ステップが終わるまで、ほかの端末でこのスタックの Terraform を動かさない。古いコードで apply すると、タグとコスト配分タグの変更が戻る。
- **TODO化**: ステップ一覧の各項目を 1 つの TODO にする。コミットは各ステップで `site` → アンブレラのポインタの 2 段階。
