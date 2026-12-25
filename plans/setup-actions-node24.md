---
type: Plan
status: planning-breakdown
steps:
  implement: todo
  wrap-up: todo
---

# setup-uv・setup-node を Node.js 24 対応の版へ上げる 実装プラン

> CI の方針のプラン（`ci-policy`）の報告事項から移した。着手する前に「決めること」を決め、[プランレビュー](guides/plan-writing.md#プランレビューサブエージェントに1回依頼する必須)を受けて `ready` にする。

## やること

`astral-sh/setup-uv@v6` と `actions/setup-node@v4` を、Node.js 24 で動く版へ上げ、CI の「Node.js 20 is deprecated」の警告を消す。

今は GitHub が Node.js 24 で強制的に動かしているので、壊れてはいない（2026-12-25 の run 51824963370 で警告を確認）。

## 前提になる事実

2026-12-25 に、各リポジトリのタグ・`action.yml`・リリースノートで確かめた。

| Action       | 今  | Node.js 24 になる版 | 最新      |
| ------------ | --- | ------------------- | --------- |
| `setup-uv`   | v6  | v7 から             | `v10.4.2` |
| `setup-node` | v4  | v5 から             | `v7.2.0`  |

`setup-uv` の互換性の無い変更:

- v7: 入力 `server-url` を削除（使っていない）
- v8: `@v8` のような短いタグを出さなくなった。v8 以降は `@v10.4.2` のように完全な版か SHA で書く。短いタグで書けるのは `@v7` まで
- v9: キャッシュの整理（`prune-cache`）が既定で無効になった
- v10: `enable-cache: auto` のとき、`pull_request_target`・`workflow_run`・`release` ではキャッシュを使わない

## 読むべきファイル・推奨Grep

- Grep: `setup-uv@|setup-node@`（`.github/workflows/` と `tools/.github/workflows/`。隠しフォルダなので `rg --hidden`）— 使っている場所と `with` の入力
- `maintenance/docs/dependency-policy.md` — 版を上げるときの方針
- `setup-node` の v5・v6・v7 のリリースノート — 互換性の無い変更（まだ読んでいない）

## 触るファイル

- 変更 `.github/workflows/` の `umbrella-check.yml`・`ci-time-report.yml`・`dependency-refresh.yml`・`model-refresh.yml`（両方の Action か `setup-uv`）、`skill-site.yml`・`openrouter-site.yml`・`tools-site.yml`（`setup-node`）
- 変更 `tools/.github/workflows/tool-release.yml`（サブモジュール。`setup-uv` 2 か所、`setup-node` 1 か所）

`gaw-issue-triage.lock.yml` は生成物で、すでに `setup-node` v7.0.0 を使っているので触らない。

## 決定事項・注意点

- GitHub Actions はタグ指定のままにし、`actions.lock` は使わない（`dependency-policy` のプランで決めた）。
- **決めること**: `setup-uv` を `@v7` にするか、最新を完全な版で書くか。完全な版は、自動では上がらない代わりに、中身が変わらない。
- `umbrella-check.yml` の 4 つのジョブは必須チェック。落ちると、すべての PR がマージできなくなる。ジョブの名前は変えない。
- `tool-release.yml` は PR の CI では動かない。次のリリースで初めて試されるので、入力の変更を先に読んで確かめる。
- キャッシュの既定が変わるので、上げる前後で CI の時間を比べる（`just ci-time-report`）。

## ルール更新ポイント

- 完全な版で書くことにしたら、`maintenance/docs/dependency-policy.md` に、誰がいつ上げるかを書く。

## 進め方

- **実行主体**: メインエージェント。サブモジュールの `tools` は 2 段階でコミットする。

## 報告事項

## 完了記録
