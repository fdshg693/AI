# Step5 本番記録（取得あり）

## claude-cli（2026-12-06）

取得: Claude Code 2.1.319 → 2.1.337。差分 1 ファイル（help_result.yaml、14KB）、束 1、Oversize なし。取得は 1 秒未満。

### 起動したサブエージェント

| 手順       | モデル | 数  | 所要 / トークン      | 備考                                       |
| ---------- | ------ | --- | -------------------- | ------------------------------------------ |
| 4 要約     | haiku  | 1   | 27s / 47k            | 束 1 つ                                    |
| 5 特定     | haiku  | 1   | 138s / 115k          | `rg -l` とローカルの `claude <sub> --help` |
| 5 読み直し | sonnet | 1   | 13s / 45k            | 要確認 4 件                                |
| 6 編集     | haiku  | 2   | 13s / 51k・12s / 44k | 注記 1 文の追加だけなので haiku（並列）    |

起動元は差分・束を読んでいない。手順 7 の `git diff` だけを読んだ（生成物の help_result.yaml を含め数十行）。

### 要約（手順 4）の要点

- 追加: サブコマンド `accept-program [path]`
- 意味の変化: `rm`（一覧から外し worktree を消す。会話は残る）、`doctor`（`/doctor` で修復の案内が消えた）、`--autocompact`（「100k–1M」→「100k 以上」）、`--bare`・`--safe-mode`（組織の managed プラグインの hook は残る）、`--restricted`（プラグインの言語サーバーも起動しない）、`-n/--name`（クラウドセッションにも名前を付ける）
- 文言だけの変更は 16 フラグ分を「省略」とまとめて返した（Step4 の指示が効いた）

### 手順 5 の候補と最終判断

| スキル・箇所                                                       | Haiku  | Sonnet | 最終   | 根拠                                                                                          |
| ------------------------------------------------------------------ | ------ | ------ | ------ | --------------------------------------------------------------------------------------------- |
| claude-code-debugging logs-and-settings.md:49                      | 更新   | —      | 更新   | `--safe-mode` を「全カスタマイズを無効化」とだけ書いている。managed の hook は残る            |
| claude-logs-investigate SKILL.md:59                                | 更新   | —      | 更新   | 同上                                                                                          |
| claude-code-debugging testing.md:60-64                             | 要確認 | 対象外 | 対象外 | 「managed policy の hook は safe-mode でも残る」と既に書いており誤りではない                  |
| claude-code-openai-gateway compatibility-and-troubleshooting.md:55 | 要確認 | 対象外 | 対象外 | 「managed policy は残り得るので完全分離とは言わない」と既に留保している                       |
| claude-cli-use SKILL.md:71（`--bare` で範囲を絞る）                | 要確認 | 対象外 | 対象外 | 全 hook を止めるとは書いていない                                                              |
| writing-subagents subagent.md:135（`autoCompactWindow`）           | 要確認 | 対象外 | 対象外 | CLI フラグの変化を frontmatter キーへ広げない。docs スナップショットは 100000〜1000000 のまま |
| `/doctor`・`rm`・`accept-program` ほか                             | 対象外 | —      | 対象外 | 修復の案内に依存する記述なし。新機能が未記載なのは「書き足せる」                              |

### 手順 6 の編集

- claude-code-debugging（1.0.2 → 1.0.3）・claude-logs-investigate（1.0.4 → 1.0.5）: `--safe-mode` の行に「管理者管理（managed）の設定と、組織の managed プラグインの hook は残る」を足した。claude-logs-investigate は周りに合わせて半角括弧に起動元が直した。
- frontmatter の description は変えていないので CATALOG.md は再生成していない。

### 観察

- Step4 で足した 3 区分の出力が効いた。Haiku が条件付きの 4 件を更新対象に混ぜず「要確認」に分け、Sonnet の読み直しで 4 件とも対象外になった。
- 特定役は CLI の変化（`--autocompact`）を frontmatter キー（`autoCompactWindow`）に広げず、要確認に留めた（Step4 の制約が効いた）。
- 読み直し役が範囲外の気付きを返した: subagent.md:135 の「環境変数が優先し、frontmatter は効かない」は新しい changelog と食い違う可能性がある。CLI ヘルプの差分の範囲外なので、claude-code の回で拾えるかを見る。
- 編集役の Haiku は既存の括弧の全角・半角に合わせなかった。値の置き換えでも、周りの表記に合わせる指示を足すとよい（Step6 で README に入れるか判断する）。
