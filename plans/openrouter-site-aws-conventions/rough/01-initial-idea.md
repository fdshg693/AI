---
type: Rough Plan
status: drafting
---

# openrouter-site の AWS 構成を共通規約に合わせる ラフプラン

## 元の依頼（2026-12-19）

`/Users/seiwan/C/aws-study/external` に AWS サービスの利用方針があるので、それに沿うようにしたい。このリポジトリで他に AWS を使っている箇所（`site/openrouter-site` だけの認識）も直す。

## 対象

AWS のリソースを持つのは `site/openrouter-site/infra/`（本体と `bootstrap/` の 2 ルート）だけだった。git 管理の `*.tf`・CDK / SAM の定義・`aws` CLI の呼び出し・workflow を調べた結果で、他の Terraform は Azure・GCP・さくらのクラウド。これから作る `infra/skill-tools-telemetry/` は [skill-tools-telemetry](../../skill-tools-telemetry/00-overview.md) で最初から規約に合わせるので、ここでは扱わない。

規約は `temp/aws-conventions/`（aws-study の `external/` へのシンボリックリンク。gitignore 済みなので、無い端末では `ln -s <aws-study のパス>/external temp/aws-conventions` で張る）。入口は `temp/aws-conventions/README.md`。

## 規約との差

コードを読んだだけで、AWS の実際の状態は確かめていない。

| 規約                                   | 今の状態                                                                          | 直し方                                                                                                                       |
| -------------------------------------- | --------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| タグ `Repo` / `RepoPath`（必須）       | `Project`・`ManagedBy` だけ                                                       | `infra/versions.tf` の `default_tags` に `Repo = "AI-site"`、`RepoPath = "AI-site/openrouter-site"` を足す。既存のタグは残す |
| コスト配分タグに触れない（必須）       | `budget.tf` の `aws_ce_cost_allocation_tag.project` が `Project` を有効化している | このスタックの管理から外し、変数 `manage_cost_allocation_tag` も消す                                                         |
| Budget の絞り込み                      | `Project` タグで絞っている                                                        | `RepoPath`（aws-study が有効化済み）で絞る                                                                                   |
| 共有 state バケット（推奨）            | 専用の `openrouter-site-tfstate-<アカウント ID>`。`bootstrap/` で作成             | 共有バケットの `AI-site/openrouter-site/prod/terraform.tfstate` へ移し、専用バケットと `bootstrap/` を消す                   |
| backend の設定                         | `backend.hcl` は gitignore、example だけコミット。bucket を手で書く               | `backend/prod.hcl` をコミットし、bucket は `init` のレシピが組み立てて渡す                                                   |
| タグが付かないリソースへの対処（必須） | refresher のロググループは Terraform 管理・保持 14 日。ECS・RDS・ASG は無い       | 変更なし。`aws_scheduler_schedule` は規約でも「対処しない」                                                                  |
| 独自ドメイン                           | 使っていない（`*.cloudfront.net`）                                                | 変更なし                                                                                                                     |
| 公開 Web の認証（推奨）                | 認証なし                                                                          | 変更なしの想定。公開情報だけの静的サイトなので、例外の理由を README に書く                                                   |
| 機密情報（必須）                       | 実値はコミットされていない                                                        | 変更なし                                                                                                                     |

## 進める順

apply・state の移行・削除は、それぞれ実行前にユーザーの確認を取る。

1. タグを足し、Budget の絞り込みを `RepoPath` に変え、コスト配分タグを管理から外す。plan で置き換え（`must be replaced`）が無く、差分がタグの更新と Budget・コスト配分タグの分だけであることを確かめてから apply する。
2. state を退避し（リポジトリの外へ。移行を確かめたら消す）、`backend.tf`・`backend/prod.hcl` を用意して `-migrate-state` で移す。plan が「No changes」になることを確かめる。
3. 古い state バケットを消す。`bootstrap/` の state は、bootstrap を実行した端末のローカルにしかない（この Mac に `bootstrap/terraform.tfstate` がある）。`prevent_destroy` を外し、全バージョンを空にしてから destroy し、フォルダを消す。
4. 規約の「完了の確認」を行い、`Repo`・`RepoPath` の値を aws-study の管理者に伝える。

1 と 2 を分けるのは、移行後の plan を「No changes」で判定できるようにするため。

## 一緒に直すもの

- `justfile`（アンブレラ）: `openrouter-site-init` を足し、Terraform を使う `openrouter-site-*` レシピの前提にする。冒頭のコメントの「bootstrap → backend.hcl → init」も直す
- `registry/local-configs.yaml`: `site/openrouter-site/infra/backend.hcl` の宣言を消す
- `site/openrouter-site/infra/`: `.gitignore`、`backend.hcl.example`（削除）、`versions.tf`（`required_version` を `backend.tf` へ移す）、`README.md`（構成表・初回の準備・壊し方）
- `site/openrouter-site/AGENTS.md`: `backend.hcl` を gitignore する記述
- `site/AGENTS.md`: 「AWS の共通規約」節（規約の場所、`Repo`・`RepoPath` の値、共有 state バケット、apply 前の確認）

`.github/workflows/openrouter-site.yml` と `scripts/deploy.sh` は Terraform の state を読まないので、変更は要らない見込み。

## 迷っている点

- **`Project` のコスト配分タグの外し方**: 普通に消すと destroy になり、`Project` がアカウント全体で Inactive に戻る。他に `Project` で費用を見ているものがあると壊れるので、`removed` ブロック（`destroy = false`）で state からだけ外し、有効のまま残す案を推す。残すか無効にするかは aws-study の管理者（ユーザー）が決める。
- **`RepoPath` の値**: コードを持つ GitHub リポジトリは `AI-site` なので `AI-site/openrouter-site` とした。アンブレラ基準の `AI/site/openrouter-site` にする案もある。後から変えると費用の行が分かれるので、apply 前に確定する。`skill-tools-telemetry` の `AI-infra/…` と基準を揃える。
- **Budget の切り替え**: `RepoPath` を付ける前の費用は数えられず、反映にも最大 24 時間かかる。月 $0.01 の規模なので、切り替えた月の数え漏れは許容でよさそう。

## 次にやること

1. 上の 3 点をユーザーに確認する。
2. 読み取りだけで現状を確かめる（`terraform plan`、`Project` コスト配分タグの状態、bootstrap の state がどの端末にあるか）。
3. [plan-writing.md](../../guides/plan-writing.md) の形式で詳細プランにする。
