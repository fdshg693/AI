---
type: Plan Step
status: implementing-in-progress
---

# Step 1: サポートが終わった版の更新

## やること

終了済みの Node 20・Terraform 1.15・Python 3.9／3.10 を指定している場所を、サポートのある版へ上げる。

## 読むべきファイル

- 優先: [`staticwebapp.config.json`](../../site/skills-site/public/staticwebapp.config.json)、[`skill-site.yml`](../../.github/workflows/skill-site.yml) — API がどうデプロイされるか
- 各 Terraform ルートの `justfile`・README — 初期化の引数と、必要なログイン
- 残りの確認: `git grep --recurse-submodules -nE 'node:20|node20|Node 20|>=20|>=3\.(9|10)"' -- ':!**/output/**'`

## 触るファイル

- `site/skills-site/public/staticwebapp.config.json` — `apiRuntime` を `node:22` に
- `site/skills-site/api/package.json`、`tools/openrouter/package.json`、`tools/linear-cli/package.json`、`tools/llm/aim2/package.json` — `engines` を `>=22` に
- `tools/openrouter/README.md` — 「Node 20 以上」の記述
- `tools/openrouter/tsup.config.ts`・`tools/llm/aim2/tsup.config.ts` — `target` の `node20` を `node22` に
- `@types/node` が `^20` の 4 つ — `openrouter-site`・`tools/openrouter`・`aim2` は `^22`、Lambda（Node 24）で動く `refresher` は `^24` に。`pnpm-lock.yaml` も変わる
- `site/openrouter-site/refresher/tsup.config.ts` — `target` を `node24` に
- `skills` の単体スクリプト 7 つ — `requires-python` を `>=3.11` に。`browser` の `authoring-playwright-agents`・`searching-playwright-docs`（2 つ）・`using-playwright-cli` と、`coding` の `review`（3 つ）。本文に対応版の記述があれば合わせる
- `mise.toml` — `terraform` を 1.17 系の最新パッチに

## 決定事項・注意点／落とし穴

- **Node 22 も 2027-04-30 に終了する。** 公式の対応表に 24 が無いので、上げるのと同時に例外が要る。登録先は Step 5 で作る。
- `aim2`・`linear-cli` は CI で確かめられない。`aim2` は手元で型検査とテスト、`linear-cli` は起動だけ確かめる。
- 単体スクリプトを触るついでに、版の指定が無い依存に範囲を書く（`review` の `diff_report.py` の `pathspec` など）。触らないスクリプトは直さない。
- Terraform のプロバイダは上げない。`.terraform.lock.hcl` に差分が出たら、理由を確かめてから残す。
- Terraform は、VM 用の `infra/ai-logs/terraform` 直下を除く 8 つのルートで `init -backend=false` と `validate` を行う。`plan` はログインできるものだけで行い、差分が無いことを見る。できなかったルートは完了記録に書く。**`apply` はしない**（新しい版が state に書かれると、古い版の端末から扱えなくなるおそれがある）。
- ほかの端末は、`main` を取り込んだあとに `mise install` が要る。
- `tools` の変更で CLI の版が自動で上がり、`main` に入ると `openrouter` の Release が出る。

## ルール更新ポイント

無し（基準の文書は Step 5 で作る）。

## 進め方

- **実行主体**: メイン。Terraform の `validate` は、ルートごとに独立しているので並列に流してよい。
- **TODO化**: 「Node」「Python のスクリプト」「Terraform」の 3 つ。
- **完了条件**: 上の検索で対象が残っていない。CI が通る。デプロイ後に、公開中の `skills-site` のスキル提案（API）が応答する。

## 計画との差分

- 版の変更と手元の検証は済んだ（2026-12-22）。詳細は [progress/01-end-of-life.md](progress/01-end-of-life.md)。
- **残り**: push 後に CI が通ることと、デプロイ後に公開中の `skills-site` のスキル提案（API）が応答することを確かめ、このステップを完了にする。
- Terraform の `plan` は、この端末に state と `terraform.tfvars` がある 3 ルートだけで行った（差分なし）。残り 5 ルートは `validate` まで。
