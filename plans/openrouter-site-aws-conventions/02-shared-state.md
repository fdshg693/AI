---
type: Plan Step
status: implementing-done
---

# Step 2: state を共有 state バケットへ移す

> [01-tags-and-budget.md](01-tags-and-budget.md) の続き。Step 1 の apply とコミットが済み、plan が「No changes」であることが前提。

## やること

1. 移行前の plan が「No changes」であることと、共有バケットに `AI-site/openrouter-site/` の key が無いことを確かめる。
2. `terraform state pull` の結果をリポジトリの外へ退避する（`umask 077`。置き場所は消し忘れないようユーザーに伝える）。
3. `site/openrouter-site/infra/` のコードと設定を直す。`justfile` とローカルの `backend.hcl` にはまだ触らない。
4. ユーザーの確認を取り、規約の「既存の state を移す」の `-migrate-state` で移す。
5. [移行の判定](#移行の判定)を行う。
6. 判定が通ってから `justfile`・`registry/local-configs.yaml`・文書を直し、[レシピの確認](#レシピの確認)をしてコミットする。

## 読むべきファイル・実行推奨Grep

**移行の手順を確認するため（優先度: 高）**

- 読む: `temp/aws-conventions/state_backend.md` の「規約」「既存の state を移す」「注意点」

**揃える書き方を確認するため（優先度: 高）**

- 読む: `infra/skill-tools-telemetry/terraform/backend.tf`・`backend/prod.hcl`、`infra/skill-tools-telemetry/scripts/manage.py` の `init()`
- 読む: `justfile` の `openrouter-site-*` — Terraform を呼ぶのは `plan`・`deploy`・`refresh`・`set-github-vars`・`url` の 5 つ

**古い設定の消し残しを確認するため（優先度: 中）**

- Grep: `backend\.hcl`（アンブレラと `site/`。`plans/` は除く）

## 触るファイル

### 新規

- `site/openrouter-site/infra/backend.tf` — `required_version = ">= 1.10.0"` と `backend "s3" {}`
- `site/openrouter-site/infra/backend/prod.hcl` — `key`（`AI-site/openrouter-site/prod/terraform.tfstate`）・`region`・`encrypt`・`use_lockfile` の 4 つだけ

### 変更

- `site/openrouter-site/infra/versions.tf` — `required_version`・`backend` とそのコメントを消す
- `site/openrouter-site/infra/budget.tf` — Step 1 の `removed` ブロックを消す
- `site/openrouter-site/infra/.gitignore` — `backend.hcl` の行は残し、残す理由をコメントに書く
- `site/openrouter-site/infra/README.md` — state の説明、「初回の準備」のローカル設定と `init`（`just openrouter-site-init` に置き換え）、「日々の運用」の apply の手順。`bootstrap/` の記述は Step 3 で消す
- `site/openrouter-site/AGENTS.md` — `infra/backend.hcl` の記述
- `justfile` — `openrouter-site-init` を足し、上の 5 つのレシピの前提にする。これらの `terraform` には `mise exec --` を挟む（`maintenance/docs/justfile-conventions.md` の「mise経由での実行」）。`# AWS` のコメントも直す
- `registry/local-configs.yaml` — `site/openrouter-site/infra/backend.hcl` の項目を消す

### 削除

- `site/openrouter-site/infra/backend.hcl.example`

## 決定事項・注意点／落とし穴

| 決定                                                                                                    | 理由                                                                                                                                                                   |
| ------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `openrouter-site-init` は、bucket の引数の中で `$(aws sts get-caller-identity …)` を展開する 1 行にする | 二重引用符の中の `$(…)` は sh と PowerShell の両方で動くので、OS ごとに分けなくてよい。アカウント ID を取れなければ存在しないバケット名になり、`init` が失敗して止まる |
| レシピの `init` は `-reconfigure -input=false`。移行の 1 回だけ `-migrate-state` を手で打つ             | 移行をレシピに残すと、後で誤って state をコピーしうる                                                                                                                  |
| `justfile` は移行の判定が通ってから変える                                                               | 先に変えると、確認を待つ間に誰かがレシピを動かしただけで空の共有 state につながり、移行元の接続先も失われる                                                            |
| `.gitignore` の `backend.hcl` は残す                                                                    | ほかの端末に古い `backend.hcl`（アカウント ID 入り）が残っていると、行を消した途端に未追跡ファイルとして現れ、コミットしかねない。`backend/prod.hcl` には一致しない    |

- **移行が終わるまで `init -reconfigure` をしない。** `-reconfigure` は state を移さずに接続先だけを変えるので、空の state につながり、plan が「全リソースを新規作成」になる。この状態で apply しない。
- エージェントから移すときは確認の入力に答えられないので、ユーザーの確認を取った後に `-force-copy` を付ける。手順 1 で移行先が空だと確かめておくのはこのため。
- 共有バケットが見つからない・権限が無いときは、別アカウントの認証情報を疑う。新しいバケットは作らない。
- `local-configs-check` は、example が `site` の index から消えたのに `local-configs.yaml` の項目が残っていると落ちる。`site` をコミットする前に項目も消しておく。間にほかのアンブレラのコミットを挟まない。
- `init` を前提にすると、`just openrouter-site-url` などの標準出力に `init` のログが混ざる。出力を取り込む呼び出し元は無いので許容する。
- 戻すときは、コードを戻して `init -reconfigure -backend-config=backend.hcl` で古いバケットにつなぐ。そのため、ローカルの `backend.hcl` と古い state は Step 3 まで残す。移行後に新しい側で apply した場合、古い state は最新ではないので、この方法では戻さない。

### 移行の判定

- 新しい接続先での plan が「No changes」。
- `state pull` の `resources` と `outputs` が、退避した state と一致する（`lineage` と `serial` は変わってよい）。
- 共有バケットの `AI-site/openrouter-site/prod/` に `terraform.tfstate` がある。

### レシピの確認

- `just openrouter-site-plan` が「No changes」、`just openrouter-site-url` が公開 URL を返す。
- `just --justfile maintenance/scripts/justfile local-configs-check` が、`site` の変更をステージした後で通る。

## 実行中に判明した変更

- 移行の判定から `lineage` の一致を外した。移行先が空だと、Terraform 1.15.8 は `lineage` を採番し直し、`serial` を 1 にする（`internal/states/remote/state.go` の `PersistState`）。実際の差もこの 2 つだけだった。
- 退避した state は `~/tfstate-backup/AI-site_openrouter-site-prod.tfstate`（この Mac）。Step 3 の完了後に消す。

## ルール更新ポイント

- `site/openrouter-site/AGENTS.md`: アカウント ID などを書かない規約の括弧書きを、「bucket は `just openrouter-site-init` が組み立てて渡す。`backend/prod.hcl` に bucket を書かない」に直す

## 進め方

- **実行主体**: メインのエージェント。移行の前で止まってユーザーの確認を待つ。
- **TODO化**: 「退避とコードの変更」「確認と移行・判定」「`justfile`・宣言・文書とコミット」の 3 項目。`justfile` と `registry/local-configs.yaml` は、`site` のポインタ更新と同じアンブレラのコミットに入れる。
