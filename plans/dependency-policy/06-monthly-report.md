---
type: Plan Step
status: implementing-in-progress
---

# Step 6: 月次の仕組み

## やること

月 1 回、終了日・脆弱性・遅れをまとめて issue で知らせる。手元のエージェントが、メジャー更新を混ぜずにまとめ更新できるコマンドを用意する。待機期間 7 日を設定し、Dependabot alerts を有効にする。

## 読むべきファイル

- 優先（手本）: [`model-refresh.yml`](../../.github/workflows/model-refresh.yml)、`maintenance/scripts/check/model_refresh_report.py` とそのテスト
- 入力の情報源と制約: [02-mechanisms](../dependency-refresh/progress/02-mechanisms.md) の「サポート期限」「自前の月次レポート」「安全に上げるための設定」
- `maintenance/scripts/precommit/` の `uv lock` を行うタスクと `tests/test_sync_uv_lock.py` — 待機期間の影響

## 触るファイル

- `pyproject.toml`・`uv.lock` — `exclude-newer`
- `pnpm-workspace.yaml` — `minimumReleaseAge`
- `maintenance/scripts/check/dependency_refresh_report.py` とテスト（新規）
- `maintenance/scripts/check/update_locks.py` とテスト（新規。Python と npm の両方）
- `.github/workflows/dependency-refresh.yml`（新規）
- `maintenance/scripts/justfile`・`justfile`・`umbrella-check.yml`
- `maintenance/docs/dependency-policy.md` — 月次の手順
- GitHub の設定: アンブレラ・`mcps`・`skills`・`infra` の Dependabot alerts

## 決定事項・注意点／落とし穴

- CI の uv は `required-version` の範囲の最新が入るので、待機期間が効かない（`setup-uv` の仕様）。守らせるなら、`setup-uv` の `version` に完全な版を書く。

### 待機期間

- **uv は `pyproject.toml` に書く。コマンドの引数では付けない。** 引数だけだと、次の普通の `uv lock`（コミット時のフックを含む）がロックを無視し、全体を最新まで上げる。
- 設定した時点で、公開から 7 日未満の版は下がることがある。差分で確かめる。
- `claude-agent-sdk` は除外する。`agentflow` が公開直後の版を下限にしていて、解決に失敗することがある。
- pnpm は `minimumReleaseAge` を明示すると、条件に合う版が無いときに失敗する。急ぐ修正は `minimumReleaseAgeExclude` で外す。
- pnpm は `install` のときにも、ロックの中の版に待機期間を当てることがある。7 日未満の版がロックにあると CI も落ちうるので、導入時に確かめ、急ぐ修正の手順にも書く。
- ルートの設定は、別のロックを持つ `admin-web`・`web-lookup`・`doc-transcription` には効かない。上げるときに自分で 7 日を守る。
- 脆弱性の修正は待たない。外し方と、後で戻すことを手順に書く。

### Python のまとめ更新

- `uv lock --upgrade` は使わない。間接依存のメジャー更新まで入る。
- `update_locks.py python` は、`--dry-run` の結果から、メジャー・0.x のマイナー・月次から外す依存を除き、残りだけを上げる。上げなかったものは一覧で出す。共有する依存に引かれてメジャーが上がったら、失敗にする。
- npm は `^` の範囲の中で上げる。サブモジュールの `package.json` を書き換えない方法を使い、アンブレラの PR だけで済ませる。

### 月次レポート

- 権限と issue の扱いは `model-refresh.yml` に合わせる。リポジトリは書き換えない。
- issue を立てる条件: 期限の基準（6 か月前・Terraform の 2 系列）に入ったものがある、新しい脆弱性がある、例外の見直し日を過ぎた、まとめ更新の対象がある。例外に登録済みのものだけなら立てない。
- 期限は、言語の終了日とクラウドの廃止日の早い方で見る。endoflife.date に無いもの（Static Web Apps）は、例外の見直し日で扱う。
- 情報源の 1 つが取れなくても、残りは出す。取れなかったことを必ず書く（「問題なし」と読ませない）。
- issue は公開される。載せるのはパッケージ名・版・公開済みのアドバイザリの ID まで。**このリポジトリで突けるかどうかの判断は書かない。**
- 脆弱性は `uv audit` で調べる。今の版では `pip-audit` の検出を全部含み、件数の差は数え方だけだった（[記録](progress/06-monthly-report.md)）。実験的な機能なので、出力を読めなければ「調べられなかった」と書く。

### Dependabot alerts

- **有効にする前にユーザーに確認する。** 更新 PR の機能は有効にしない。
- 有効にしたら、アンブレラで `uv.lock` の分が出るかを最初に確かめる。出なければ、Python は月次レポートだけで見ることを文書に書く。
- サブモジュールの中にだけあるロックは、そのサブモジュールでしか検知できない。

## 残っていること

- `main` に入れたあと、`gh workflow run dependency-refresh.yml` を 2 回動かし、issue が立つことと、同じ issue が更新されることを確かめる。済んだら、このステップを完了にする。

## 計画との差分

詳細は [progress/06-monthly-report.md](progress/06-monthly-report.md)。

- 更新のスクリプトは、npm も扱う `update_locks.py` にした。月次から外す依存の読み取りを共用するため。
- 当面直せない脆弱性を登録する `advisories` を `registry/versions.yaml` に足した。無いと、直せないものが毎月 issue を立てる。
- `fastmcp` 4.2.11 を待機期間から外した。外す設定は Step 8 で消す。

## ルール更新ポイント

- `dependency-policy.md`: 誰が・いつ・何を見るか、更新の手順、急ぐ修正の入れ方。
- `gh-actions-lifecycle.md`: 新しいワークフロー。
- `uv-workspace.md`: 待機期間を引数で付けないこと。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 「待機期間」「更新コマンド」「レポートとワークフロー」「Dependabot alerts」の 4 つ。
- **完了条件**: ワークフローを `main` に入れたあと（入るまで手動では動かせない）、`workflow_dispatch` で 1 回動かし、issue が立つ。もう一度動かすと、同じ issue が更新される。手元で `uv lock --check` が通る。
