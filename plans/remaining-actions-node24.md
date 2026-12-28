---
type: Plan
status: implementing-in-progress
steps:
  update-skill-site: done
  update-tools-site: done
  update-codex-triage: done
  verify-setup-actions: paused
  verify-deploy: paused
  wrap-up: todo
---

# 残りの Node.js 20 の Action を上げる 実装プラン

> `setup-uv`・`setup-node` を上げたプランの残りを引き継いだ。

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

### 上げ先と互換性

リリースノートと、版の間のソースの差分で確かめた。使っている入力の名前と意味は変わらない。

| Action                  | 上げ先 | 互換性の無い変更                                                                     | 影響                                                                        |
| ----------------------- | ------ | ------------------------------------------------------------------------------------ | --------------------------------------------------------------------------- |
| `upload-artifact`       | `v6`   | なし（`src/` の変更は無く、実行環境と依存だけ）                                      | なし                                                                        |
| `download-artifact`     | `v7`   | v5: ID で 1 つだけ取るときの展開先                                                   | なし（名前で取っている）                                                    |
| `configure-pages`       | `v6`   | なし                                                                                 | なし                                                                        |
| `upload-pages-artifact` | `v5`   | v4: ドットで始まるファイルを含めない                                                 | なし（`main` の run 51832656053 の tar の 67 件に、該当するファイルは無い） |
| `deploy-pages`          | `v5`   | なし（v5.0.1 で、状態を確かめる間隔が固定 5 秒から最大 30 秒まで延びるようになった） | ほぼなし（完了に気づくのが少し遅れうる）                                    |
| `github-script`         | `v8`   | なし（v9 は `require('@actions/github')` が使えなくなる）                            | なし                                                                        |

- どれも Actions Runner 2.327.1 以上が要るが、GitHub のランナーだけを使っているので問題ない。
- 上げる前の `skill-site.yml`（`main` の run 51832656169）は、`skills-site-dist` が 291 ファイル、`skills-site-api` が 15 ファイル。上げたあとの API の件数をこれと比べる。サイトの件数はスキルの増減で変わる。

## 読むべきファイル・推奨Grep

- `.github/workflows/` の `skill-site.yml`・`tools-site.yml`・`codex-issue-triage.yml` — 使っている `with` の入力
- `maintenance/docs/dependency-policy.md` — 版を上げるときの方針

## 触るファイル

- 変更 `.github/workflows/skill-site.yml`・`tools-site.yml`・`codex-issue-triage.yml`

## 決定事項・注意点

- 上げ先は、`dependency-policy.md` の「メジャー更新は、理由があるときだけ」に従い、警告が消える最小のメジャー版にする。最新（`upload-artifact` v7、`download-artifact` v8、`github-script` v9）の新機能は使わない。
- GitHub Actions はタグ指定のままにし、`actions.lock` は使わない。
- `upload-artifact` と `download-artifact` は組で使う。片方だけを上げない。
- `skill-site.yml` の API の artifact は、`path` に除外（`!`）を使い、`node_modules` と `local.settings.json` を外している。上げたあとも外れていることを、PR の run の件数と artifact の中身で確かめる。
- PR で試せるのは `skill-site.yml` の `upload-artifact` だけ。`download-artifact` と、`tools-site.yml` の 3 つは `main` でしか動かず、マージすると本番のデプロイで初めて試される。落ちたらすぐ戻せるように、サイトごとにコミットを分ける。作業ブランチには無関係な変更も多いので、戻すときはマージ全体ではなく、該当の 1 コミットだけを revert する。
- `codex-issue-triage.yml` は PR では動かない。`OPENAI_API_KEY` がリポジトリに登録されておらず、今は `@codex` と書いても `github-script` のジョブまで進まない。スクリプトが使うのは `github.rest` と `context` だけで、v8 の変更は実行環境だけなので、`actionlint` と差分の確認で済ませる。

- 同じ作業ツリーに別の作業の未コミット変更があるので、コミットには対象のファイルだけを入れる。
- `.github/workflows/references/codex-action.md` に残る `github-script@v7` は、上流の README の写しなので直さない。
- `skill-tools-live.yml` も `setup-uv@v7` を使うが、まだ `main` に無い新しいワークフローなので、このプランでは確かめない。

## ルール更新ポイント

- なし（最小の版を選ぶ判断は、`dependency-policy.md` の今の方針から導ける）。

## ステップの内容

- `update-skill-site`: `upload-artifact`・`download-artifact` を上げる（1 コミット）
- `update-tools-site`: Pages の 3 つを上げる（1 コミット）
- `update-codex-triage`: `github-script` を上げる（1 コミット）
- `verify-setup-actions`: 2027-01-01 の定期実行 3 本の結果を確かめたら終わり。`tool-release.yml` の `setup-node` は期日が無いので待たず、報告事項で扱う
- `verify-deploy`: PR の CI と API の artifact の中身、マージ後の 2 つのデプロイ、両サイトの表示と検索 API の応答、`skill-site.yml`・`tools-site.yml` の警告が消えたことを確かめる（push とマージはユーザーの指示を待つ）。`codex-issue-triage.yml` は動かないので対象外

確かめ方: `mise x actionlint -- actionlint`、`just versions-check`、PR の CI、マージ後のデプロイと警告。

## 進め方

- **実行主体**: メインエージェント。
- 更新の 3 つを先に行う。確認の 2 つは外部を待つので、順番は入れ替わってよい。

## 中断メモ

- **済んだこと**: 3 つのワークフローの更新（`26b5ff7`・`27203c0`・`e214ba5`）。`actionlint` と `just versions-check` は通った
- **残り**: PR とデプロイの確認、定期実行の確認
- **次にやること**: push して PR を作り、`skill-site.yml` の `skills-site-api` が 15 ファイルのままかを見る
- **再開条件**: push はユーザーの指示、定期実行の確認は 2027-01-01 以降

## 報告事項

- [ ] `tool-release.yml` の `setup-node` v7 はまだ動いていない。次に Node のパッケージの版を出す時に確かめる
- [ ] `OPENAI_API_KEY` が登録されておらず、`codex-issue-triage.yml` は動かない

## 完了記録
