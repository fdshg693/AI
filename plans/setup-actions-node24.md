---
type: Plan
status: implementing-done
steps:
  implement: done
  wrap-up: done
---

# setup-uv・setup-node を Node.js 24 対応の版へ上げる 実装プラン

> CI の方針のプラン（`ci-policy`）の報告事項から移した。

## やること

`astral-sh/setup-uv@v6` と `actions/setup-node@v4` を、Node.js 24 で動く `setup-uv@v7` と `setup-node@v7` へ上げ、CI の「Node.js 20 is deprecated」の警告に、この 2 つが出ないようにする。ほかの Action の警告は対象外（報告事項）。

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

`setup-node` の互換性の無い変更（2026-12-26 にリリースノートと v7 の `action.yml` で確かめた）:

- v5: `packageManager` があると自動でキャッシュする。pnpm も対象
- v6: 自動のキャッシュを npm だけに限った。このリポジトリは pnpm なので効かない
- v7: ESM に移行し、ダミーの `NODE_AUTH_TOKEN` を出さなくなった（`registry-url` を使っていないので影響なし）。v4 にあった入力 `always-auth` も無い（使っていない）

使っている入力は、`setup-uv` が `version`、`setup-node` が `node-version`・`cache`・`cache-dependency-path` だけで、どれも v7 に残っている。`setup-uv@v7` の `prune-cache` と `enable-cache` の既定は v6 と同じ。

## 読むべきファイル・推奨Grep

- Grep: `setup-uv@|setup-node@`（`.github/workflows/` と `tools/.github/workflows/`。隠しフォルダなので `rg --hidden`）— 使っている場所と `with` の入力
- `maintenance/docs/dependency-policy.md` — 版を上げるときの方針

## 触るファイル

- 変更 `.github/workflows/` の `umbrella-check.yml`・`ci-time-report.yml`・`dependency-refresh.yml`・`model-refresh.yml`（両方の Action か `setup-uv`）、`skill-site.yml`・`openrouter-site.yml`・`tools-site.yml`（`setup-node`）
- 変更 `maintenance/docs/dependency-policy.md`
- 変更 `tools/.github/workflows/tool-release.yml`（サブモジュール。`setup-uv` 2 か所、`setup-node` 1 か所）

`gaw-issue-triage.lock.yml` は生成物で、すでに `setup-node` v7.0.0 を使っているので触らない。

## 決定事項・注意点

- GitHub Actions はタグ指定のままにし、`actions.lock` は使わない（`dependency-policy` のプランで決めた）。
- `setup-uv` は `@v7` にする。目的の警告が消える最小の更新で、キャッシュの既定も変わらない。`dependency-policy.md` の「メジャー更新は、理由があるときだけ」にも合う。v7 は 2026-03 の v7.6.0 から更新が無いので、次に上げる理由ができたら、完全な版で書くことになる。
- `setup-node` は `@v7` にする。v5 は pnpm でも自動でキャッシュするので、pnpm を入れないジョブ（`umbrella-check.yml` の `check`・`workspace-tests`）で落ちるおそれがある。
- `umbrella-check.yml` の 4 つのジョブは必須チェック。落ちると、すべての PR がマージできなくなる。ジョブの名前は変えない。
- `tool-release.yml` は PR の CI では動かない。`setup-uv` は `tools` の `main` への push で毎回試される。`setup-node` は、Node のパッケージに新しい版があるときまで試されない。
- `skill-site.yml`・`openrouter-site.yml`・`tools-site.yml` は、PR でビルドまで試せる。`main` へマージすると、本番へのデプロイも走る。
- `model-refresh.yml`・`dependency-refresh.yml`・`ci-time-report.yml` は毎月 1 日と手動でだけ動く。手動で動かすと issue が作られることがあるので、2027-01-01 の定期実行で確かめる。
- push は `tools` を先にする。逆だと、サブモジュールの checkout が失敗して必須チェックが全部落ちる。
- `dependency-policy` の Step 8（uv 0.14 系へ）も `tool-release.yml` の近い行を変える。こちらを先に入れる。
- `setup-uv` のキャッシュのキーが変わるので、最初の 1 回は必ず外れる。CI の時間は、何回か動いたあとに `just ci-time-report` で比べる。

## ルール更新ポイント

- `maintenance/docs/dependency-policy.md` に、`setup-uv` は v8 以降に短いタグが無いことを書く。

## 作業単位

- [x] `tools` の `tool-release.yml` を上げ、サブモジュールでコミットする
- [x] アンブレラの 7 つのワークフローを上げ、`tools` のポインタと一緒にコミットする（`dependency-policy.md` も）

確かめ方: 古い版の参照が残っていないこと、`actionlint`（`mise x actionlint -- actionlint`）、`just versions-check`。2 つの Action が警告に出ないことと必須チェックの成功は、push したあとの CI で見る。

## 進め方

- **実行主体**: メインエージェント。サブモジュールの `tools` は 2 段階でコミットする。

## 報告事項

- 確認済み（2026-12-26）: AI#40 の CI は、必須の 4 ジョブを含めてすべて成功し、2 つの Action は Node.js 20 の警告に出なくなった。`tool-release.yml` は AI-tools#26 のマージ後の run 51827756939 で成功した（新しい版が無いので、`setup-node` は動いていない）。
- 未確認: `model-refresh.yml`・`dependency-refresh.yml`・`ci-time-report.yml` は、2027-01-01 の定期実行で見る。`tool-release.yml` の `setup-node` は、次に Node のパッケージをリリースするときに見る。
- Node.js 20 の Action がほかにも残っていて、警告は全部は消えない。`skill-site.yml` の `upload-artifact@v4`・`download-artifact@v4`、`tools-site.yml` の `configure-pages@v5`・`upload-pages-artifact@v3`・`deploy-pages@v4`、`codex-issue-triage.yml` の `github-script@v7`。

## 完了記録

2026-12-26 に完了。AI-tools#26 と AI#40 で `main` に入れ、マージ後の CI とデプロイも成功した。未確認の項目と残りの Action は `remaining-actions-node24.md` に書き写した。ユーザーの了承を得て、このプランを削除する。
