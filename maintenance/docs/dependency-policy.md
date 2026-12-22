---
type: Design Decision
title: 依存と版の更新方針（registry/versions.yaml）
description: Explains when this repository upgrades languages, tools and libraries (6 months before end of life, a 7-day cooldown, one compatible batch a month, majors only for a reason), where each version's source of truth is (mise.toml, .python-version, packageManager, uv required-version), how registry/versions.yaml records banned versions, exceptions with a review date and dependencies held back from the monthly update, and what `just versions-check` reads and reports. Use before adding or changing a language, tool or library version in a manifest, Dockerfile, workflow or cloud runtime, when versions-check fails or warns, or when deciding whether to take a major upgrade.
tags: [repo-wide]
generated: { by: reference_agent/claude-opus-5-6, at: 2026-12-22T00:00:00Z }
status: draft
---

# 依存と版の更新方針（registry/versions.yaml）

版をそろえ、互換性のある範囲の更新を月に 1 回まとめて行う。メジャー更新は、理由があるときだけ行う。

基準の数値・使わない版・例外・月次から外す依存は [`registry/versions.yaml`](../../registry/versions.yaml) に置く。生成の入力ではなく**検査の入力**で、実際の指定と `just versions-check` で突き合わせる。**現在の版は書かない**。版の正本は、次のマニフェストとロックファイル。

| 対象       | 正本                                                        | そろえる単位       |
| ---------- | ----------------------------------------------------------- | ------------------ |
| Node       | `mise.toml`                                                 | メジャー           |
| Terraform  | `mise.toml`                                                 | マイナー           |
| Python     | `.python-version`                                           | マイナー           |
| pnpm       | ルートの `package.json` の `packageManager`                 | 版の全体           |
| uv         | ルートの `pyproject.toml` の `[tool.uv]` `required-version` | この範囲に入ること |
| ライブラリ | `uv.lock`・`pnpm-lock.yaml`                                 | —                  |

## 更新の基準

### 言語・ツール

- 言語の終了日と、クラウドの実行環境の廃止日のうち、早い方の **6 か月前**から上げる。
- Terraform は終了日が前もって公表されない。終了済みになるか、最新から **2 系列**遅れたら上げる。
- 上げ先が無いときは、理由と見直し日を付けて[例外](#例外)に登録する。
- クラウドで動くものと、それをテストするワークフローは、その実行環境の版にする。正本と違う版になるので、これも例外に登録する。
- 配布物の下限（`engines`・`requires-python`）は、その系列が終了したら上げる。早く上げると、入れられる人が減るだけになる。

### ライブラリ

- 公開から **7 日**たった版だけを採る。脆弱性の修正は待たない。
- 0.x のマイナーは互換性が無いことがあるので、メジャーと同じに扱う。
- メジャー更新をする理由は、脆弱性の修正、旧版の終了、必要な機能、本番との版の不一致のどれか。
- 月次でまとめて上げるのは、CI で動くテストかビルドがあるものだけ。無いものは、脆弱性の修正とサポート終了のときだけ上げる（[月次から外す依存](#月次から外す依存)）。
- 単体スクリプト（PEP 723 のヘッダを持つもの）の依存には、中身を触るときに範囲を書く。一括では直さない。検査もしない。

### 脆弱性

| 状況                                   | 期限     |
| -------------------------------------- | -------- |
| 公開中のもので、実際に突ける           | すぐ     |
| 影響しうる                             | 次の月次 |
| 条件に当たらない（使っていない機能等） | 急がない |

リポジトリは公開されている。実際に突ける脆弱性は、issue・PR・文書に書かず、ユーザーに直接伝える。

## SSOT の書き方

版は必ず引用符で囲む（`3.10` は YAML では数値の 3.1 になる。検査が形式の誤りとして止める）。`reason` はどの項目でも必須。

### 使わない版

`banned` の `up_to` は、その系列と、それより古いすべてを禁止する。

1. 置き換える参照を、全サブモジュールで直す
2. `banned` に足し、`just versions-check` がエラー無しで終わることを確かめる（先に当たる所を見るだけなら `just versions-check --warn-only`）
3. サブモジュールの修正とポインタの更新が入る PR で、一緒に `main` へ入れる。`banned` だけを先に入れると CI が落ちる

### 例外

`exceptions` は、`tool`・`version`・`paths` がすべて当たる指定だけを、禁止版と不一致の両方の検査から外す。`version` は前方一致で、`"22"` は 22.x を指す。別の版に変えると例外は効かなくなるので、消し忘れない。

`review_by`（見直し日）は、実行環境の廃止日が分かっていればその 6 か月前にする。見直し日が来たら、上げ先ができたかを確かめる。できていれば上げて例外を消し、できていなければ日付を延ばす。

### 月次から外す依存

`monthly_hold` には、直接使っているものがどれも CI でテストされていない依存を書く。ロックファイルは全体で共有しているので、テストの有るものも使う依存（`openai`・`uvicorn` など）は外せない。CI にテストを足したら、ここから消す。

## 検査（just versions-check）

`maintenance/scripts/check/check_versions.py` が、アンブレラと全サブモジュールの追跡ファイルを読む。CI（`umbrella-check.yml`）でも動く。pre-commit には入れない。

| 見つけたもの                                                             | 扱い   |
| ------------------------------------------------------------------------ | ------ |
| 使わない版の指定。下限（`engines`・`requires-python`）が許す場合も含む   | エラー |
| 正本との不一致                                                           | 警告   |
| 版を読み取れない指定（`latest`、値の分からない式）、解析できないファイル | 警告   |
| 見直し日を過ぎた例外、どこにも当たらない例外                             | 警告   |

期限切れを警告にとどめるのは、その日から無関係な PR が止まるのを避けるため。言語の終了日は、外部への問い合わせが要るので、この検査では見ない。

読むのは、次の形式だけ。本文から版らしい文字列を拾うと誤検出が多い。

- `mise.toml`、`.python-version`
- `package.json` の `packageManager` と `engines`、`pyproject.toml` の `requires-python`、単体スクリプトのヘッダの `requires-python`
- Dockerfile の `FROM`・`COPY --from` と、Node・pnpm・uv を入れる `RUN`
- `.github/workflows/` の `setup-*` の入力とコンテナのイメージ
- `staticwebapp.config.json` の `apiRuntime`、Terraform の `runtime`

下限は、禁止版を許すかどうかだけを見る。`>=22` は Node 26 も許すので、不一致ではない。Terraform の `required_version` は、使う版を決めるものではないので見ない。

上流の写し（`**/output/**`）・`plans/`・`templates/`・`tests/`・コンパイル済みのワークフロー（`*.lock.yml`）・`infra/ai-logs` の VM 関連は読まない。新しい入れ方（別のイメージや `RUN` の書き方）を足したら、スクリプトの `_IMAGES`・`_RUN_PATTERNS` に足す。足さないと、検査されないまま通る。

## 関連

- [repo-ssot-pattern](./repo-ssot-pattern.md) — SSOT の一覧
- [model-selection](./model-selection.md) — 同じ形の、AI モデルの SSOT と検査
- [gh-actions-lifecycle](./gh-actions-lifecycle.md) — gh-aw の版と、`pr-agent` のダイジェストの上げ方
