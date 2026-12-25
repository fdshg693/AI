---
type: Plan
status: planning-research
steps:
  verify-setup-actions: todo
  update-actions: todo
  wrap-up: todo
---

# 残りの Node.js 20 の Action を上げる 実装プラン

> `setup-uv`・`setup-node` を上げたプランの残りを引き継いだ。着手する前に各 Action のリリースノートを読み、上げ先を決め、[プランレビュー](guides/plan-writing.md#プランレビューサブエージェントに1回依頼する必須)を受けて `ready` にする。

## やること

1. 前の更新のうち、まだ動いていないワークフローを確かめる。
2. Node.js 20 で動く Action の残り 6 種類を上げ、CI の「Node.js 20 is deprecated」の警告を消す。

今は GitHub が Node.js 24 で強制的に動かしているので、壊れてはいない。急がない。

## 前提になる事実

### 前の更新

2026-12-26 に、`setup-uv` を v6 から v7 へ、`setup-node` を v4 から v7 へ上げ、`main` に入れた（AI#40、AI-tools#26）。`umbrella-check.yml` と公開サイトの 3 つのワークフロー（デプロイを含む）は成功した。`tool-release.yml` は `setup-uv` だけが動いて成功した（run 51827756939）。

まだ動いていないもの:

| 対象                                                                | 確かめる時期                                                  |
| ------------------------------------------------------------------- | ------------------------------------------------------------- |
| `model-refresh.yml`・`dependency-refresh.yml`・`ci-time-report.yml` | 2027-01-01 の定期実行                                         |
| `tools/.github/workflows/tool-release.yml` の `setup-node`          | 次に Node のパッケージ（`openrouter` など）の新しい版を出す時 |

- 月次のワークフローを手動で動かすと、issue が作られることがある。定期実行の結果を見る。
- `setup-uv` はキャッシュのキーが変わった。CI の時間は `just ci-time-report` で上げる前と比べる。並列のジョブが同じキーを保存しようとして出る「Unable to reserve cache」の警告は、ジョブの成否に影響しない。
- 失敗したら、使っている入力を疑う前に、`setup-node` の自動キャッシュ（v7 は npm だけが対象）と、`setup-uv` が選んだ uv の版（ルートの `required-version` の範囲の最新）を見る。

### 残っている Action

2026-12-26 に、`*.lock.yml` を除く全ワークフロー（アンブレラと `tools`）の Action の `action.yml` で確かめた。

| Action                     | 使っている所             | Node.js 24 になる版                    | 最新     |
| -------------------------- | ------------------------ | -------------------------------------- | -------- |
| `upload-artifact@v4`       | `skill-site.yml` 2 か所  | v6 から                                | `v7.0.2` |
| `download-artifact@v4`     | `skill-site.yml` 2 か所  | v7 から                                | `v8.0.2` |
| `configure-pages@v5`       | `tools-site.yml`         | v6                                     | `v6.0.0` |
| `upload-pages-artifact@v3` | `tools-site.yml`         | v5（中で `upload-artifact` v7 を使う） | `v5.0.1` |
| `deploy-pages@v4`          | `tools-site.yml`         | v5                                     | `v5.0.1` |
| `github-script@v7`         | `codex-issue-triage.yml` | v8 から                                | `v9.0.0` |

## 読むべきファイル・推奨Grep

- 上の 6 つの Action の、今の版から上げ先までのリリースノート — 互換性の無い変更（まだ読んでいない）
- `.github/workflows/` の `skill-site.yml`・`tools-site.yml`・`codex-issue-triage.yml` — 使っている `with` の入力
- `maintenance/docs/dependency-policy.md` — 版を上げるときの方針

## 触るファイル

- 変更 `.github/workflows/skill-site.yml`・`tools-site.yml`・`codex-issue-triage.yml`

## 決定事項・注意点

- **決めること**: 各 Action の上げ先。`dependency-policy.md` の「メジャー更新は、理由があるときだけ」に従い、警告が消える最小の版を基本にする。
- GitHub Actions はタグ指定のままにし、`actions.lock` は使わない。
- `upload-artifact` と `download-artifact` は組で使う。片方だけを上げない。
- `skill-site.yml` の API の artifact は、`path` に除外（`!`）を使い、`node_modules` と `local.settings.json` を外している。上げたあとも外れていることを確かめる。
- PR で試せるのは `skill-site.yml` の `upload-artifact` だけ。`download-artifact` と、`tools-site.yml` の 3 つは `main` でしか動かず、マージすると本番のデプロイで初めて試される。落ちたらすぐ戻せるように、サイトごとにコミットを分ける。
- `codex-issue-triage.yml` は PR では動かない。確かめ方を、着手前に決める。

## ルール更新ポイント

- なし。

## 作業単位

- [ ] まだ動いていないワークフローの結果を確かめる
- [ ] `skill-site.yml` の `upload-artifact`・`download-artifact` を上げる
- [ ] `tools-site.yml` の Pages の 3 つを上げる
- [ ] `codex-issue-triage.yml` の `github-script` を上げる

確かめ方: `mise x actionlint -- actionlint`、`just versions-check`、PR の CI、マージ後のデプロイと警告。

## 進め方

- **実行主体**: メインエージェント。
- 確認（1 つめ）を待たずに、Action の更新を先に行ってよい。

## 報告事項

## 完了記録
