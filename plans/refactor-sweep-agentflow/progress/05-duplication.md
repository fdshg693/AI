# Step 5: 重複の共通化

## 前後の件数（`just analyze`、2026-12-18）

| カテゴリ         | 開始時 | 分類を直した後 | 完了時 |
| ---------------- | -----: | -------------: | -----: |
| duplication      |    100 |             42 |      6 |
| intentional-copy |    244 |            302 |    302 |

complexity は 931 → 920。ほかのカテゴリは変わっていない。jscpd は重複 1 組を両側で 2 件と数える。

- **58 件は直したのではなく分類を変えた**。単体でインストールするもの同士（`web-research` の各 CLI、azspeech と imagegen、pwdo と pwq、スキルと `infra/ai-logs`、`dogfood.py` と agentflow、Kilo のプラグインの `.ts`）の重複で、共通化には新しい依存が要る。プランの決定（了承が無ければパッケージ内だけ）に従い残した。
- **36 件は共通化して解消した**。
- **残る 6 件は意図して残した**: todo_runner と todo_detail_runner の `run()` のシグネチャ（2）と `run_loop(...)` への受け渡し（2）、tav-cli の `main()` の出だし（2、105 トークン）。前の 4 件を消すには公開の引数を dataclass にまとめる変更が要る。

## 共通化したもの

| 場所                                  | 共通関数                                                                                                   |
| ------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| agent-tooling `core/`                 | `bash._iter_read_paths`、`scoped.tool_input_paths`                                                         |
| agent-tooling `adapters/common/` 新規 | `rule_context.py`、`notify_session.py`、`popup_args.py`、`transcript.py`（ビルドで各フックにインライン化） |
| agent-logs                            | `adapters/base.py` の `tally_records`                                                                      |
| agentflow                             | `common/cli.py` の `run_todo_loop`                                                                         |
| dynamic_prompt                        | `repo/gate_credentials.py` の `CredentialWritesMixin`                                                      |
| skill-tools                           | `file_lock.py`、`lazy_exports.py`                                                                          |
| vscode-profiles・aim・tav-cli         | `jsonc._string_end`、`aim_cli._chat_request`・`_finish_call`、`map_site_titles.add_map_filter_args`        |
| skills                                | `extract_log.py` の読み込み・絞り込み・書き出し、review の `diff_common.REPORT_HELP`                       |

## 7 実行の比較

どれも `stop_reason: all_done`、1 反復 1 タスク完了、検証の fail は 0、表に無い変更なし。

| 実行（findings）                                                                                   | モデル | 件数（解消） | 反復 |  トークン |    費用 |  所要 | 手直し                                |
| -------------------------------------------------------------------------------------------------- | ------ | -----------: | ---: | --------: | ------: | ----: | ------------------------------------- |
| [dup-agent-a](../../../workflow/agentflow/dogfood/findings/20261218T072627Z-todo_runner-49c2.md)   | sonnet |        8 (8) |    3 |   199,500 | $0.3464 |  2:35 | docstring、生成物の作り直し           |
| [dup-agentflow](../../../workflow/agentflow/dogfood/findings/20261218T072903Z-todo_runner-31b5.md) | sonnet |        6 (2) |    1 |    75,727 | $0.1754 |  0:49 | AGENTS.md の 1 行                     |
| [dup-tools-b](../../../workflow/agentflow/dogfood/findings/20261218T073508Z-todo_runner-4b54.md)   | sonnet |        4 (4) |    2 |   113,117 | $0.2213 |  0:48 | docstring                             |
| **sonnet 合計**                                                                                    |        |      18 (14) |    6 |   388,344 | $0.7431 |  4:12 |                                       |
| [dup-tools-a](../../../workflow/agentflow/dogfood/findings/20261218T072628Z-todo_runner-9e85.md)   | terra  |        6 (6) |    3 |   410,512 |       — |  4:54 | なし                                  |
| [dup-agent-b](../../../workflow/agentflow/dogfood/findings/20261218T073050Z-todo_runner-55be.md)   | terra  |        8 (8) |    3 |   464,786 |       — |  4:01 | docstring、README、生成物の作り直し   |
| [dup-mcps](../../../workflow/agentflow/dogfood/findings/20261218T073122Z-todo_runner-c444.md)      | terra  |        2 (2) |    1 |   122,073 |       — |  1:01 | なし                                  |
| [dup-skills](../../../workflow/agentflow/dogfood/findings/20261218T073224Z-todo_runner-2fd7.md)    | terra  |        6 (6) |    2 |   298,599 |       — |  2:18 | 1 か所（format で読みにくくなった行） |
| **terra 合計**                                                                                     |        |      22 (22) |    9 | 1,295,970 |       — | 12:14 |                                       |

- 合計が 40 件なのは、tav-cli の `main()` の 2 件をどの実行にも渡さなかったため。agentflow の残り 4 件は目標文で変えないと書いたもので、失敗ではない。
- 精度に差は無かった。1 反復あたりは sonnet 約 65k、terra 約 144k トークン（terra はキャッシュの読み取りを含む）。
- プランは「1 実行で 1〜3 組、途中で検証が落ちる反復が続く」と見込んだが、1 組 = 1 タスクにしたので途中の失敗は無かった。
- 所要時間は検証の長さが違い、2 本を同時に走らせたので、速さの比較には使えない。

## 検証

- 取り込み後に agent-tooling 564・agent-logs 54・agentflow 546・skill-tools 721・dynamic_prompt 274・aim 95・tav-cli 68・vscode-profiles 80・`maintenance/scripts` 216 がすべて pass（maintenance 以外は開始時と同じ件数。maintenance は分類のテストを 1 つ足した）。
- テストの無い `extract_log.py` は、変更前後を 28 通りの引数で動かして出力が同じことを確かめた。tav-cli の 2 つの map スクリプトは `--help` と引数の既定値を比べた。review の 2 つは `--help` だけを動かした。
- `generate-check` を通し、`just hooks-update`・`just sub-agent-hooks-update` を流した。macOS・Windows の通知の実機では試していない。
