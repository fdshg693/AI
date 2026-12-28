---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  usecases: done # tools のプランの Step 1
  server: done # infra のプランの Step 1〜5
  hook: done # agent-compat のプラン
  cli: todo # tools のプランの Step 2〜4
  registry: todo # 置き場所の基準の例外と、導入の案内
  other-devices: todo # ほかの端末のフックと CLI の更新、推奨版（infra の Step 6）
  resume-and-gaps: todo # tools のプランの Step 5〜6
  wrap-up: todo
---

# agent-mailbox の使い勝手の改善 実装プラン（親プラン）

## やること

agent-mailbox に、無人の実行（`dispatch`）・フォルダ単位の宛先・環境ごとの通知の停止（`dismiss`）・後回し（`snooze`）を足す。実装の内容は各リポジトリのプランにあり、ここには順序と、アンブレラの小さな変更だけを書く。

| 順  | リポジトリ   | プラン                                                 | 次へ進む条件                                    |
| --- | ------------ | ------------------------------------------------------ | ----------------------------------------------- |
| 1   | tools        | `plans/agent-mailbox-usability` の Step 1              | ユースケースから見た漏れを、各プランに反映した  |
| 2   | infra        | `plans/agent-mailbox-places-and-hiding` の Step 1〜5   | 配り終え、古い CLI とフックが動くことを確かめた |
| 3   | agent-compat | `plans/agent-mailbox-hook-places.md`（完了・削除済み） | この Mac のフックが、フォルダ宛の依頼を絞れる   |
| 3   | tools        | 同 Step 2〜4（3 の agent-compat と並行してよい）       | この Mac で `dispatch --run` が通った           |
| 4   | umbrella     | このプランの registry                                  | コミットした                                    |
| 5   | umbrella     | このプランの other-devices と、infra の Step 6         | 全端末でフックと CLI を更新した                 |
| 6   | tools        | 同 Step 5〜6（5 を待たずに進めてよい）                 | —                                               |

tools の Step 3（`claude -p` の調査）は、2 と並行してよい。

## 読むべきファイル・実行推奨Grep

- 優先: `maintenance/docs/repo-layout.md` の「置き場所の判定基準」、`maintenance/docs/tools-directory-layout.md`
- 優先: `registry/device-setup.yaml` の `agent-mailbox` の項目、`docs/integrations/cli-tools.md` の「agent-mailbox」
- `maintenance/docs/hook-distribution.md` — フックの入れ直し

## 触るファイル

### 変更

- registry: `maintenance/docs/repo-layout.md`、`docs/integrations/cli-tools.md`

## 決定事項・注意点／落とし穴

- `dispatch` は AI エージェントを起動するが、`tools/agent-mailbox` に置く。受信箱の設定・認証・場所の判定と一体で、`claude` をプロセスとして起動するだけなので。時刻や条件での起動は `workflow/automation` などに置く。この線引きを `repo-layout.md` に 1 行足す。
- `dispatch.toml` は使う端末だけに要る任意の設定なので、`registry/device-setup.yaml` には足さない。
- サーバーを先に配る。古い CLI とフックはそのまま動くので、端末の更新を待たなくてよい。更新していない端末では、フォルダ宛の依頼が同じ端末のほかのフォルダにも出る。
- フックの案内文は、もう `dismiss`・`snooze` を勧める。CLI の Step 2 が入るまで、使おうとすると失敗する。
- push とマージはユーザーが行う。推奨版は、CLI が `main` に入ってから上げる。

- `other-devices` で、Grok Build への対策も一緒に行う（完了・削除済みの `cline-cursor-transition` から移した。この Mac は済み）。
  - 端末ごとに `just hooks-update && just sub-agent-hooks-update` と、グローバルの `hooks update --global` でフックを入れ直す。古いフックは、`grok` で開いたときにもそのまま動く。
  - 旧 Cursor CLI（`agent`）を使う Mac・Linux では、`~/.cursor/grok-switch-opt-out.json` を置く（中身は空でよい）。無いと、対話で起動したときに `agent` が `grok` へ切り替わるおそれがある。Windows では切り替わらない。

## ルール更新ポイント

- `maintenance/docs/repo-layout.md` の「置き場所の判定基準」に、上の線引き。

## 進め方

- **実行主体**: メインエージェント。各プランの `status` と `steps` を見て、条件を満たしたら次へ進む。ほかの端末の更新は、その端末で行う。

## 報告事項

## 完了記録
