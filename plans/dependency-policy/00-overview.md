---
type: Plan
status: implementing-in-progress
steps:
  01-end-of-life: done
  02-fastmcp-4: done
  03-pin-artifacts: done
  04-align-toolchain: done
  05-policy-and-check: done
  06-monthly-report: done
  07-first-monthly-update: done
  08-found-issues: paused
  99-wrap-up: todo
---

# ライブラリ・言語バージョンの更新方針 整備・試験適用プラン - 概要

## 要件

- 調査・提案プラン（`dependency-refresh`）で決めた段階 C（版をそろえ、互換性のある範囲を月 1 回まとめて上げる）を、続けられる形にする。決めた基準は [dependency-policy](../../maintenance/docs/dependency-policy.md) に反映済み。
- 溜まっている分のうち、試験対象に選ばれた 3 つ（終了済みの更新、`fastmcp` 3→4、npm のまとめ更新）を実際に行う。その経験をルールに反映する。

### やらないこと

- 理由の無いメジャー更新（`typescript`・`openai`・`@linear/sdk` など）
- 初回の Python のまとめ更新。このプランで作る手順を使い、次の月次で行う
- CI で動いていないテスト（`aim2`・`admin-web`・`infra/` など）の CI への追加
- `templates/` とスキル本文にある版の例、`infra/ai-logs` の VM 関連（廃止予定）
- GitHub Actions のメジャー更新と `actions.lock` の導入

## 前提になる事実

元のデータは、調査プランの `progress/01-inventory.md` と `02-mechanisms.md`（`git show 71abe3f:plans/dependency-refresh/progress/01-inventory.md` などで開ける）。次の 4 つは、このプランを書くときに新しく分かった（2026-12-22）。

| 事実                                                                                                                                                                                                                                                                                                                              | 確かめ方                                                                                      | 使うステップ |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- | ------------ |
| **`fastmcp` 4 系では、`dynamic_prompt` の学習言語が呼び出しの間で消えることがある。** 4 系の既定のプロトコル（2026-07-28）では、要求ごとに接続が変わる。公開中のサービスも 4.2.6 なので、クライアントがこのプロトコルを使えば起きる。**Claude Code からの接続で実際に起きていた**（Step 2 で確認し、Step 3 でデプロイして直した） | 既存のテストを 3.4.6・4.2.6・4.2.10 で実行（3.4.6 は全部成功）。`fastmcp` の `Context` の説明 | 2            |
| uv の待機期間を引数だけで付けると、次の普通の `uv lock` が全体を解決し直し、最新まで上がる。`pyproject.toml` に書けば起きない                                                                                                                                                                                                     | uv 0.11.32 と小さなプロジェクトで試した                                                       | 6            |
| Node 26 には corepack が付いてこない。`admin-web` の Dockerfile は corepack で pnpm を入れている                                                                                                                                                                                                                                  | `mise` で入れた Node 26.5.0 の中身                                                            | 4            |
| pnpm 11 は 2027-04-30 に終了するので、「6 か月前から」の決定に照らすと、もう 12 へ上げる時期に入っている                                                                                                                                                                                                                          | endoflife.date                                                                                | 4            |

## 実装ステップ

| 順  | ステップ                                     | 先に要るもの | 理由                                                                                 |
| --- | -------------------------------------------- | ------------ | ------------------------------------------------------------------------------------ |
| 1   | [終了済みの更新](01-end-of-life.md)          | —            | 決定済みで、ほかに影響しない                                                         |
| 2   | [`fastmcp` 4](02-fastmcp-4.md)               | —            | 公開中のサービスの不具合かもしれないので、Step 1 より先に始めてもよい                |
| 3   | [成果物の固定](03-pin-artifacts.md)          | 2            | 先に固定すると、公開中のサービスが 3 系へ戻る                                        |
| 4   | [版をそろえる](04-align-toolchain.md)        | 1・3         | 同じファイルを触る（`mise.toml`、`dynamic_prompt` の Dockerfile）                    |
| 5   | [方針と検査](05-policy-and-check.md)         | 1・4         | 禁止版は、参照を直してから登録しないと CI が落ちる                                   |
| 6   | [月次の仕組み](06-monthly-report.md)         | 3・5         | 方針の yaml を読む。CLI の上限が無いと、メジャー更新が混ざる                         |
| 7   | [最初の月次更新](07-first-monthly-update.md) | 6            | 作った手順をそのまま使って試す                                                       |
| 8   | [見つかった問題の修正](08-found-issues.md)   | 7            | ほかのステップで見つかったものを最後にまとめる。待つ必要の無い項目は先に始めてもよい |

## 主要な決定事項

調査プランでユーザーが決めたことは繰り返さない。次は、このプランで補った判断で、**★はユーザーの確認がまだ**のもの。

| 決定                                                                                                                                         | 理由                                                                                                                      |
| -------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| ★ Node は 26 にそろえる。クラウドで動くものを含むワークフローだけ、その環境の版にする（`skill-site.yml` は 22、`openrouter-site.yml` は 24） | テストした版と動く版を合わせる                                                                                            |
| ★ pnpm は 12、uv は 0.14 系へ上げて固定する（0.14 系は待機期間が明けてから、Step 8 で上げる。今は 0.13.15）。Python は 3.13 のまま           | pnpm は上の表のとおり。uv は今どこも固定していない                                                                        |
| ★ Terraform は、終了済みになるか、最新から 2 系列遅れたら上げる                                                                              | 終了日が前もって公表されない                                                                                              |
| ★ 配布物の下限（`engines`・`requires-python`）は、その系列が終了したら上げる                                                                 | 早く上げると、入れられる人が減るだけになる                                                                                |
| ★ 0.x のマイナーはメジャーと同じに扱う                                                                                                       | 互換性が無いことがある                                                                                                    |
| ★ `pr-agent.yml` の `@main` は、コンテナイメージのダイジェストで固定する                                                                     | 書き込み権限と API キーを、いつでも変わりうるコードに渡している。Action の SHA を固定しても、中で使うイメージのタグは動く |
| 現在の版は `registry/` に写さない。置くのは、基準・禁止版・例外・月次から外す依存だけ                                                        | 版の正本はマニフェストとロックファイル                                                                                    |
| CI で落とすのは禁止版だけ。期限切れと版の不一致は警告にする                                                                                  | その日から無関係な PR が止まるのを避ける                                                                                  |

### 調査プランで決めなかったこと・試さなかったこと

- GitHub Actions の `actions.lock` は使わず、タグ指定のままにする。
- Dependabot の更新 PR は使わない。選んだ仕組みに要らない。
- Static Web Apps の `node:24` は試していない。公式の対応表に無いため。`registry/versions.yaml` の例外の見直し日に、対応表を見直す。

## 変更/新規ファイル一覧

詳細は各ステップの「触るファイル」。

- **アンブレラ**: `mise.toml`、`pyproject.toml`、`uv.lock`、`package.json`、`pnpm-workspace.yaml`、`pnpm-lock.yaml`、`.devcontainer/Dockerfile`、`.github/workflows/`、`justfile`、`registry/versions.yaml`（新規）、`maintenance/scripts/check/`（新規 3 本とテスト）、`maintenance/docs/dependency-policy.md`（新規）
- **`mcps`**: `dynamic_prompt`（セッション・Dockerfile・Taskfile）、`memo`、`admin-web` の Dockerfile
- **`tools`・`workflow`**: Python 製 CLI の `pyproject.toml`、Node 製 CLI の `engines`、`tool-release.yml`
- **`site`・`skills`**: `skills-site` の API、単体スクリプト 7 つ、`web-lookup` のロック

## ルール更新ポイント

- 正本は `maintenance/docs/dependency-policy.md`（Step 5 で新規）。`AGENTS.md` には「モデル選定のSSOT」と同じ形で短い節を足す（同）。
- 既存の文書への追記: `repo-ssot-pattern.md`・`uv-workspace.md`・`tool-conventions.md`・`gh-actions-lifecycle.md`。どのステップで直すかは、各ステップに書く。

## 進め方

- **TODO化**: 各ステップを 1 TODO にし、ステップごとに PR を出す。サブモジュールの PR が先、アンブレラが後（[branch-and-pr-workflow](../../maintenance/docs/branch-and-pr-workflow.md)）。
- **ユーザーの操作・確認が要るところ**: 公開中のサービスのデプロイ、GitHub の設定変更、クラウドへのログイン。該当するステップに書く。実行者が勝手に行わない。
- **公開範囲**: リポジトリは公開されている。実際に突ける脆弱性が見つかったら、プラン・issue・PR に書かず、ユーザーに直接伝える。
- **後片付け**: 残す必要のある事実は、消す前に `maintenance/docs/dependency-policy.md` へ移す。
