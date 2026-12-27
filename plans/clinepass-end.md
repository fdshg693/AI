---
type: Plan
status: ready
steps: # 上から実行順
  register-openrouter-ids: todo # cline の surface に OpenRouter の ID を足す
  wait-submodules: todo # workflow と skills のプランが終わるのを待つ
  retire-cline-pass: todo # cline-pass/* を退役にする
  wrap-up: todo
---

# ClinePass の終了に対応する 実装プラン（親プラン兼 registry の変更）

ClinePass と Cline クレジットは **2027-01-15 に終わる**（<https://docs.cline.bot/joining-replit.md>）。その日を過ぎると、`cline-pass` を使う実行はすべて失敗する。cline コアは、プロバイダを OpenRouter に替えて残す（2026-12-28 ユーザー決定）。

Cursor / Grok Build の対応は別のプラン [cline-cursor-transition](cline-cursor-transition/00-overview.md)。互いに待たない。

## やること

順序と、アンブレラの `registry/`・`maintenance/` の変更を受け持つ。

| 順  | リポジトリ  | プラン                         | 次へ進む条件                                       |
| --- | ----------- | ------------------------------ | -------------------------------------------------- |
| 1   | アンブレラ  | この `register-openrouter-ids` | `just models-check` がエラー 0                     |
| 2   | `workflow/` | `plans/cline-openrouter.md`    | 全ステップが終わり、アンブレラのポインタも更新済み |
| 2   | `skills/`   | `plans/cline-provider-docs.md` | 同上。どちらも 1 を待たずに始めてよい              |
| 3   | アンブレラ  | この `retire-cline-pass`       | `just models-check` がエラー 0                     |

- **register-openrouter-ids**: `models.yaml` の `kimi-k3.1-pro`・`deepseek-v4.1-flash`・`glm-5.3` に、`core: cline` で OpenRouter の ID の surface を足す。確かめる前なので `verified_at` は付けず、`how` に未確認と書く。
- **wait-submodules**: 上の 2 つのプランの完了を待つ。workflow の結果を受けて、確かめた ID に `verified_at` と `how` を付ける。
- **retire-cline-pass**: `cline-pass/*` の surface を消し、`retired` に 1 件で足す。`allow` と `model-selection.md` を合わせる。

期限の目安: 2027-01-10 までに全部を終える。間に合わないときも、workflow の設定例の変更だけは先に終える。

## 読むべきファイル・実行推奨Grep

**書き換える場所を確かめるため（優先度: 高）**

- 読む: `registry/models.yaml` — `cline-pass/` が出る所（`models` の surface、`retired` の 3 件、`allow` の 3 件、`note`）
- 読む: `maintenance/docs/model-selection.md` の「新しいモデル・ツールを足すとき」 — `retired` に足すのは、参照を直した後
- Grep: `cline-pass|ClinePass|Cline Pass`（`output/`・`node_modules/` を除く。サブモジュールも） — 残りの参照

**検査の動きを確かめるため（優先度: 中）**

- 読む: `maintenance/scripts/check/check_model_refs.py` の `_PATTERNS`・`retired_match`・`EXCLUDED`

## 触るファイル

### 変更

- `registry/models.yaml`
- `maintenance/docs/model-selection.md`・`maintenance/docs/index.md` — ClinePass の説明（frontmatter の `description` と、それを写した索引、サブスクリプション課金のコアの列挙、ID の表記の例、検査のパターンの説明、手元で確かめる ID）
- `maintenance/scripts/tests/test_check_model_refs.py` — `cline-pass/*` の 1 件で全 ID が退役と判定されること

`check_model_refs.py` の `cline-pass/` のパターンは**残す**。消すと、残った参照を見つけられなくなる。

## 決定事項・注意点／落とし穴

| 決定                                                                              | 理由                                                                                                      |
| --------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| `retired` の `cline-pass/` の 3 件を `cline-pass/*` の 1 件にまとめる             | 今の後継は `cline-pass/` の ID を指しており、終了後は使えない。先に書いた個別の行が残ると、そちらに当たる |
| 後継は「同じモデルの OpenRouter の ID（cline の `provider_id` は `openrouter`）」 | モデルは OpenRouter にもあり、入口だけが変わる                                                            |
| 日付付きの記録は書き換えず、`allow` に ID を足す                                  | 当時何を動かしたかの記録なので、書き換えると事実と食い違う                                                |
| `glm-5.3` は、workflow のプランで動けば残し、動かなければ `models` から外す       | 確かめた実績が `cline-pass/` の ID にしか無い。動くことだけを条件にし、役割は付けない                     |

- 退役を先に入れると、CI と、`cline-pass/` を含むファイルのコミットが止まる。必ず最後にする。
- `allow` に足りない ID: `cores/*/AGENTS.md` と `model-comparison.md` の `cline-pass/glm-5.3`、`config.example.toml` に日付付きの記録として残す分。`just models-check --warn-only` で、漏れを先に出す。
- ID の表記は OpenRouter と同じになるので、「コアごとに表記が違う」例から ClinePass を外す。
- 返金の申請（`app.cline.bot/refund-request`）はユーザーが行う。サインインが 2027-01-15 で止まるので、その前に。

## ルール更新ポイント

- `maintenance/docs/model-selection.md`: 上の変更だけ。新しい規則は足さない。

## 進め方

- **実行主体**: メインエージェント。サブモジュールのプランは、それぞれのリポジトリで進める。`wait-submodules` の間は `paused` にする。

## 報告事項

- [ ] ClinePass に残りがあれば、返金の申請をユーザーが 2027-01-15 より前に行う（プラン作成時）

## 完了記録
