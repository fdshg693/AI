---
type: Plan Step
status: implementing-in-progress
---

# Step 4: 言語・ツールの版をそろえる

## やること

手元・CI・Docker の Node・pnpm・uv を決めた版にそろえ、版を書く場所を減らす。版を宣言していない gh-aw と、固定していない `pr-agent` もここで直す。

| 対象   | そろえる版                                                     | 正本                                             |
| ------ | -------------------------------------------------------------- | ------------------------------------------------ |
| Node   | 26 の最新。`skill-site.yml` は 22、`openrouter-site.yml` は 24 | `mise.toml`                                      |
| pnpm   | 12 の最新                                                      | ルートの `package.json` の `packageManager`      |
| uv     | 0.13.15（2026-12-25 以降に 0.14 系）                           | `pyproject.toml` の `[tool.uv] required-version` |
| Python | 3.13（変更無し）                                               | `.python-version`                                |

## 計画との差分

詳細は [progress/04-align-toolchain.md](progress/04-align-toolchain.md)。

- **残りは「uv を 0.14 系へ上げる」と「`model-refresh.yml`・`pr-agent.yml` の動作確認」。** CI・マージ・`admin-web` のデプロイは済んだ。`model-refresh.yml` は 2027-01-01 の定期実行で、`pr-agent.yml` は次に PR へ `/review` などをコメントしたときに確かめる。
- **`admin-web` のイメージは、タグが `latest` のままだと terraform に差分が出ず切り替わらない。** 今回は `task cloud:admin:build ADMIN_IMAGE_TAG=<タグ>` でビルドし、そのタグを `infra/terraform/admin_image.auto.tfvars`（gitignore）に書いて適用した。`cloud:admin:build` は、MCP のように自動でそうする形にはまだなっていない。
- **uv は 0.13.15 で固定した（ユーザーが決定）。** 0.14.0 は公開から 5 日で、待機期間に足りない。2026-12-25 以降に上げる。直す場所は `pyproject.toml` の `required-version`、`mise.toml`、`.devcontainer/Dockerfile`、`tool-release.yml` の 2 か所、`mcps/dynamic_prompt/infra/Dockerfile`。最後の 1 つを変えたら、MCP のデプロイも要る。
- **`pnpm/action-setup` を v4 から v6 へ上げた。** pnpm 12 への対応が v6.1 で入ったため。`version: 12` では古い版が入る不具合があるので、`tool-release.yml` には完全な版を書く。
- Node のイメージとワークフローは `26` の指定のままで、パッチは自動で上がる。`mise.toml` だけ 26.15.0 と書く。
- `admin-web` の `@types/node` は 24 のまま。[Step 7](07-first-monthly-update.md) で上げる。

## 読むべきファイル

- 優先: `mise.toml`、`.devcontainer/Dockerfile`、`mcps/dynamic_prompt/admin-web/Dockerfile`、`tools/.github/workflows/tool-release.yml`
- pnpm 12 の移行ガイド、uv 0.12〜0.14 の変更点（`web-lookup` スキル）。使っている設定は `pnpm-workspace.yaml` にある
- `setup-node`・`setup-uv`・`pnpm/action-setup` の説明 — 版をファイルから読めるか
- gh-aw: [gh-actions-lifecycle](../../maintenance/docs/gh-actions-lifecycle.md)、`.github/workflows/justfile`

## 触るファイル

- `mise.toml`、`package.json`、`pyproject.toml`、`pnpm-workspace.yaml`、`pnpm-lock.yaml`、`uv.lock`（形式が変わる場合）
- `.devcontainer/Dockerfile` — Node・pnpm・uv
- `.github/workflows/model-refresh.yml`・`tools-site.yml`（Node 26）、`openrouter-site.yml`（24）、`umbrella-check.yml`（Node の指定を足して 26。今はランナーの既定の版で動く）
- `tools/.github/workflows/tool-release.yml` — Node・pnpm・uv
- `mcps/dynamic_prompt/admin-web/` — `Dockerfile`・`package.json`・`pnpm-lock.yaml`。`docs/INFRA.md` の「Node 22」も直す
- `mcps/dynamic_prompt/infra/Dockerfile` — uv のタグを 0.13.15 から 0.14 系へ上げる（待機期間のため、まだ上げていない）
- `.github/workflows/justfile`、`registry/device-setup.yaml` — gh-aw の版の宣言と、入れ方（新しい項目）。`docs/integrations/device-setup.md` が再生成される
- `.github/workflows/pr-agent.yml` — ダイジェストでの固定
- `tools/textgraph/uv.lock`（削除）

## 決定事項・注意点／落とし穴

- **待機期間の 7 日を、版を選ぶときに自分で守る。** 仕組みは Step 6 で入る。2026-12-22 の時点では、uv 0.14.0 と pnpm の最新はどちらも公開から 7 日たっていない。
- **uv の `required-version` が `main` に入ると、古い uv の端末ではフックを含めて uv が止まる。** `mise.toml` の `latest` は自動で上がらないので版を書き、全端末で `mise install` を行う。
- **`admin-web` の Dockerfile は corepack で pnpm を入れているが、Node 26 には付いてこない。** npm などで版を指定して入れる形に変える。
- `skill-site.yml` は API のコードもテストするので、API と同じ 22 にする。`openrouter-site.yml` は、Lambda で動く `refresher` に合わせて 24 にする。
- `tools` は単独でも CI が動くので、アンブレラのファイルから版を読めない。`tool-release.yml` には直接書き、ずれは Step 5 の検査で見つける。
- `pnpm-workspace.yaml` の `allowBuilds` に、`koffi: set this to true or false` という未記入の行がある。ビルドが要るかを確かめて決める。
- pnpm 12 への更新では、依存の版を変えない。ロックの差分が形式だけであることを確かめる。形式が変わると古い pnpm では読めないので、`main` に入れたら全端末で `mise install` が要る。
- `required-version` は範囲（今は `>=0.13.15,<0.14`、上げるときは `>=0.14,<0.15`）にする。1 つの版に固定すると、手元の uv が少し違うだけで全コマンドが止まる。
- gh-aw は、今の生成物と同じ v0.82.13 を宣言するだけにする。v1 への更新は、理由ができたら別に行う。
- `pr-agent` は、Action の SHA を固定しても、中で `pragent/pr-agent:github_action` という動くタグのイメージを使う。上流が案内している `docker://pragent/pr-agent@sha256:<digest>` の形にする。
- `admin-web` もイメージのタグが固定なので、デプロイするときは [Step 3](03-pin-artifacts.md) と同じ方法で切り替わりを確かめる。
- `admin-web` のテストは CI で動かないので、手元で型検査・テスト・イメージのビルドまで行う。デプロイはユーザーの了承を得てから行う。

## ルール更新ポイント

- `maintenance/docs/gh-actions-lifecycle.md`: gh-aw の版を宣言する場所と、`pr-agent` のダイジェストの上げ方。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 「uv」「pnpm」「Node」「gh-aw・`pr-agent`・`textgraph`」の 4 つ。1 つずつコミットし、CI で確かめる。まとめると、失敗の原因を分けられない。
- **完了条件**: 全ワークフローが通る。devcontainer と 2 つのイメージがビルドできる。
