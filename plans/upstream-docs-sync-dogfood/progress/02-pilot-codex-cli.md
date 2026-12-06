# Step2 パイロット記録（codex-cli、取得なし）

入力: `temp/upstream-docs-sync/diff/codex-cli/codex-cli-docs-output-help-result-yaml.diff`（4.5KB）。`_bundle-01.txt` を手で置いた。`_index.tsv` は無い（Step1 前の差分のため）。

## 起動したサブエージェント

| 手順       | モデル | 数  | 所要 / トークン | 備考                                                                |
| ---------- | ------ | --- | --------------- | ------------------------------------------------------------------- |
| 4 要約     | haiku  | 1   | 30s / 44k       | 束 1 つ                                                             |
| 5 特定     | haiku  | 1   | 137s / 124k     | 候補を本文 grep でも拾うよう指示。ローカルの `codex` 0.166.0 も実行 |
| 5 読み直し | sonnet | 1   | 20s / 45k       | 根拠の薄い 3 件だけ                                                 |
| 6 編集     | sonnet | 1   | 12s / 38k       | codex-sdk-use（判断が要る）                                         |
| 6 編集     | haiku  | 1   | 52s / 62k       | codex-settings（値の置き換え）                                      |

起動元は差分・束ファイルを読んでいない。起動元が読んだのは要約・報告の文面と、手順 7 の `git diff`（3 ファイル、数十行）だけで、コンテキストの消費は軽い。

## 要約（手順 4）の要点

- サブコマンド追加: `agents`・`queue`・`migrate-rollouts`・`migrate-nfs-db`（experimental）
- サブコマンド削除: `mcp-server`
- ルートのオプション追加: `--approve-for-me`・`--worktree`・`--no-daemon`
- `-a/--ask-for-approval` の値から `untrusted` が消えた（`on-request`・`never` が残る）
- `app` の説明文の言い回しだけの変更。ノイズ（時刻・版）は無かった

## 手順 5 の候補と最終判断

| スキル                              | Haiku の判断 | Sonnet の読み直し | 最終   | 根拠                                                                                                      |
| ----------------------------------- | ------------ | ----------------- | ------ | --------------------------------------------------------------------------------------------------------- |
| codex-sdk-use L25（MCP サーバー化） | 更新         | （対象外）        | 更新   | `mcp-server` 削除。代わりの手段は未確認なので注記だけ                                                     |
| codex-sdk-use L132（`untrusted`）   | 条件付き     | 対象外            | 対象外 | `@openai/codex-sdk` 0.174.0 の `ApprovalMode` 型にまだ `untrusted`・`on-failure` がある（SDK 側の不整合） |
| codex-logs L199（SQLite WAL）       | 更新         | 対象外            | 対象外 | `migrate-nfs-db` は明示的に実行する opt-in。既定の WAL は変わらない                                       |
| codex-settings（`untrusted`）       | 条件付き     | 更新              | 更新   | config-schema.json の `AskForApproval` は `on-request`・`never`・granular だけ                            |
| codex-cli-docs ほか codex-* 6 件    | 対象外       | —                 | 対象外 | 古い記述なし。新フラグが無いのは「書き足せる」で、古い記述ではない                                        |

## 手順 6 の編集

- codex-sdk-use（1.0.3 → 1.0.4）: 「MCP サーバー化」の行に、`codex mcp-server` がヘルプに無いのでガイドを確かめるよう注記。ガイドのページは curl で本文が取れず、代わりの手段は書いていない。
- codex-settings（1.0.5 → 1.0.6）: SKILL.md 手順 5 と config-reference.md の `approval_policy` から `untrusted` を外し、`untrusted`・`on-failure` は現行スキーマで受け付けないと書いた。`trust_level` の `untrusted` は触っていない。
- 編集は妥当だった。根拠の外に仕様を足していない。catalog は frontmatter の description が変わっていないので再生成していない。

## Step4 へ渡す観察

- **Haiku の特定は過剰に拾う。** 条件付きの候補（「〜なら更新」）を「更新対象」として返してきた。SKILL.md 手順 5 の「根拠が薄いものを sonnet で読み直す」が実際に効いた（3 件中 2 件を除外）。条件付きのものは「要確認」と分けて返させる出力形式にするとよい。
- **カタログだけでは本文にしか出ない語を拾えない。** 今回は指示に「skills_dir を `rg -l` で語句検索して候補に足す」を加えた。SKILL.md の 1 段階目に書いてよい。
- **ヘルプのスナップショットだけでは判断できないことがある。** 特定役・読み直し役が自分で `codex --help`・config-schema・npm の型を確かめにいった。これで判断が確定した。「必要なら上流の一次情報（ヘルプ・スキーマ）を確かめてよい」と明記するか検討。
- **CLI と SDK・設定スキーマは別の面。** CLI のフラグ値の変化を、SDK の型・設定キーにそのまま広げない（今回は SDK が古いまま）。hint か制約に入れる候補。
- Step1 より前の差分には束・索引が無い。手で束ファイルを置けば手順 4 は通る。索引が無いので手順 5 の「索引で該当片を選ぶ」は使えなかった（今回は 1 ファイルなので問題なし）。
- 特定役が PostToolUse フックの「サブエージェントに委譲せよ」という警告を受けたが、無視して進めた。害は無い。

## 完了記録

- 範囲: 手順 4〜7 を codex-cli の既存差分で通した。state と差分フォルダは変えていない（`_bundle-01.txt` の追加のみ）。
- 検証: 手順 7 で `git diff` を起動元が確認。2 スキルの `meta.version` を上げた。
- 計画との差分: 手順 5 で本文の grep と、根拠の薄い 3 件の sonnet 読み直しを足した（SKILL.md の範囲内）。それ以外は差分なし。
