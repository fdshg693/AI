---
type: Plan Step
status: implementing-in-progress
---

# Step 3: 古い state バケットと `bootstrap/` を消す

> [02-shared-state.md](02-shared-state.md) の続き。移行の判定がすべて通っていることが前提。`bootstrap/` の state があるこの Mac で行う。

## やること

1. 本体の plan が共有バケットの state で「No changes」であることと、古いバケットに `openrouter-site/terraform.tfstate`（とその `.tflock`）以外の key が無いことを、もう一度確かめる。
2. `bootstrap/main.tf` の `prevent_destroy` を外して `force_destroy = true` を足し、plan を見せてユーザーの確認を取り、apply する。この変更はコミットしない。
3. destroy の plan を保存し、消す対象（バケット 1 つとその全バージョン）と元に戻せないことを見せて、改めて確認を取ってから適用する。
4. 古いバケットが無いことと、`bootstrap/` の state のリソースが 0 件であることを確かめ、フォルダとローカルの `backend.hcl` を消す。文書を直してコミットする。
5. 本体の plan が「No changes」なら、Step 2 で退避した state を消す（`main` へのマージや Cost Explorer の反映は待たない）。
6. [完了の確認](#完了の確認)を行う。
7. aws-study の管理者（ユーザー）に、導入した `Repo`・`RepoPath` の値と、`Project` のコスト配分タグがどの Terraform にも管理されないまま有効で残っていることを伝える。

## 読むべきファイル・実行推奨Grep

**消す対象を確認するため（優先度: 高）**

- 読む: `site/openrouter-site/infra/bootstrap/main.tf` — リソースは state バケットとその設定の 6 つだけ

**完了の条件を確認するため（優先度: 高）**

- 読む: `temp/aws-conventions/README.md` の「完了の確認」、`tagging.md` の「タグの確かめ方」

**消し残しを確認するため（優先度: 中）**

- Grep: `bootstrap|openrouter-site-tfstate`（`site/openrouter-site/`・`justfile`・`registry/`）

## 触るファイル

### 変更

- `site/openrouter-site/infra/README.md` — 構成表の `bootstrap/` の行、「初回の準備」の state バケットの手順、「壊し方」の state バケットの段落を消す。壊すときも共有バケットは消さないと書く

### 削除

- `site/openrouter-site/infra/bootstrap/` — git 管理のファイルに加え、gitignore されたローカルの state と `.terraform/` も

## 決定事項・注意点／落とし穴

| 決定                                                                        | 理由                                                                                        |
| --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| 中身は手で消さず、`force_destroy = true` を apply してから destroy する     | バージョニングが有効なので、旧版と削除マーカーも消す必要がある。provider が両方まとめて消す |
| `bootstrap/` にはタグを足さない                                             | すぐ消すので、Step 1 で apply する意味が無い                                                |
| 退避した state は、バケット削除後の plan が「No changes」になるまで消さない | 古いバケットを消した後は、共有バケットのバージョニング以外で唯一の控えになる                |

- `force_destroy` は state に書き込まれて初めて効く。**先に apply しないと destroy が `BucketNotEmpty` で失敗する。**
- apply の plan は `force_destroy` の in-place 更新 1 件だけ、destroy の plan は 6 件だけのはず。バケット名が `openrouter-site-tfstate-` で始まることも見る。サイト本体のバケット（`openrouter-site-<アカウント ID>`）と名前が似ているので取り違えない。
- `bootstrap/terraform.tfstate` は、destroy の成功を確かめるまで消さない。先に消すと `terraform import` でやり直すことになる。

### 完了の確認

- 規約の「完了の確認」のうち、`seiwan.com` 以外の項目を満たす。
- Resource Explorer の付け忘れの問い合わせ（`tag:Project=openrouter-site -tag.key:RepoPath`）に、説明できないものが出ない。索引は 2 時間ほど遅れるので、出たら時間をおいて見直す。
- 本体の plan が「No changes」で、公開 URL と `/data/models.json` が 200 を返す。
- `main` へのマージ後（PR とマージはユーザーの承認を取ってから）、`openrouter-site.yml` のデプロイが成功する。
- apply から 24 時間以上たった後に、Cost Explorer の `RepoPath` 別の表示に `AI-site/openrouter-site` が出る。費用がほぼ 0 なので、出なくても失敗とはせず、Budget の絞り込みの値が正しいことを見て完了にする。

## 実行状況

「やること」の 1〜5 は 2026-12-19 に完了した。古いバケット・`bootstrap/`・ローカルの `backend.hcl`・退避した state は、どれももう無い。削除後の本体の plan は「No changes」、公開 URL と `/data/models.json` は 200、IAM ロール 3 つにも `RepoPath` が付いている。

残り（すべて済んだら完了記録を書き、`implementing-done` にする）:

- [ ] Resource Explorer の付け忘れの問い合わせをやり直す。削除直後は、索引の遅れで消した古いバケット 1 件だけが出た
- [ ] ユーザーの承認を取って `main` へマージし、`openrouter-site.yml` のデプロイの成功を確かめる
- [ ] Step 1 の apply から 24 時間以上たった後に、Cost Explorer の `RepoPath` 別の表示を見る
- [ ] aws-study の管理者（ユーザー）への連絡（「やること」の 7）が伝わったことを確かめる

## ルール更新ポイント

- 無し（`site/AGENTS.md` と `site/openrouter-site/AGENTS.md` は Step 1・2 で更新済み）

## 進め方

- **実行主体**: メインのエージェント。apply の前と destroy の前の 2 回止まり、それぞれユーザーの確認を待つ。
- **TODO化**: 「確認とバケットの削除」「フォルダの削除・文書・コミット」「完了の確認と後片付け」の 3 項目。
