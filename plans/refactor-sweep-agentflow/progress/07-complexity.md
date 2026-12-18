# Step 7: ホットスポット上位の関数の分割

## 前後の件数（`just analyze`、2026-12-18）

| カテゴリ                                 | 開始時 | 完了時 |
| ---------------------------------------- | -----: | -----: |
| complexity                               |    920 |    899 |
| うち lizard（認知的複雑度）              |    364 |    358 |
| うち ruff（C901・PLR0912・PLR0915 など） |    556 |    541 |

減った 21 件は、対象の 6 関数に付いていた指摘の全部。取り出した関数に新しい指摘は無い。ほかのカテゴリ（duplication 6・unused 0・dependency 0・bug-risk 7・simplification 6）は変わっていない。

## 分割した関数

| 関数                                         | 認知的複雑度（前 → 後） | 取り出した関数 |
| -------------------------------------------- | ----------------------: | -------------: |
| `config_cmd.py` の `_command_config_explain` |                  45 → 1 |              5 |
| `config_cmd.py` の `_command_config_show`    |                  34 → 5 |              5 |
| `manifest.py` の `_validate_entry`           |                  32 → 3 |              5 |
| `manifest.py` の `validate_manifest`         |                  27 → 0 |              5 |
| `runs.py` の `cmd_show`                      |                  46 → 5 |              9 |
| `runs.py` の `show_iteration`                |                 40 → 14 |              6 |

取り出した関数の最大は、`config_cmd.py` が 15、`manifest.py` が 11、`runs.py` が 10。

候補のうち `runs.py` の `_state_diffs`（24）と `common/loop.py` の `_iterate`（27）は手を付けていない（1 STEP 4〜6 関数の枠）。

## 4 実行の比較

どれも `stop_reason: all_done`、1 反復 1 タスク完了、表に無い変更なし、手直しなし。

| 実行（findings）                                                                                  | モデル | 件数（解消） | 反復 | トークン |    費用 | 所要 | 検証        |
| ------------------------------------------------------------------------------------------------- | ------ | -----------: | ---: | -------: | ------: | ---: | ----------- |
| [cx-manifest](../../../workflow/agentflow/dogfood/findings/20261218T075844Z-todo_runner-17ef.md)  | sonnet |        6 (6) |    2 |  155,272 | $0.2224 | 1:53 | 2 回 pass   |
| [cx-show](../../../workflow/agentflow/dogfood/findings/20261218T080051Z-todo_runner-3267.md)      | sonnet |        4 (4) |    3 |  266,230 | $0.3361 | 1:50 | 3 回 fail ※ |
| [cx-config](../../../workflow/agentflow/dogfood/findings/20261218T075843Z-todo_runner-de64.md)    | terra  |        7 (7) |    2 |  367,622 |       — | 4:36 | 2 回 pass   |
| [cx-iteration](../../../workflow/agentflow/dogfood/findings/20261218T080245Z-todo_runner-fd43.md) | terra  |        4 (4) |    2 |  361,744 |       — | 2:50 | 2 回 pass   |

※ 比較の検査の欠陥で、モデルの失敗ではない（worktree では案内のコマンドのパスが変わるのを差分と数えた）。反復 3（$0.0871、差分なし）は、この欠陥で余分に走った修正の反復。モデルの反復数・費用を比べるときは除く。

所要時間は検証の長さが違い、2 本を同時に走らせたので、速さの比較には使えない。

## 検証

- 4 件を合わせた後のコードで、skill-tools 721 passed・4 skipped、agentflow 546 passed（どちらも開始時と同じ件数）。
- 変更前のコードと同じ入力を渡し、出力が同じことを確かめた。`config show`・`config explain` 3,116 通り（標準出力・標準エラー・終了コード）、壊れた manifest 6,812 通り（戻り値とキーの順・例外のメッセージ）、`runs show` 2,002 通り（実際の記録と、ファイルを消したり値を壊したりした記録）。
- `config` と `runs` の比較は、警告・エラー・空の節などの分岐が実際に出力に現れたことも確かめた。

## 比較の検査で起きたこと

- 最初の `config` の比較は GitHub ソースの設定で実際に通信し、未認証の GitHub API を数百回呼んでレート制限にかかった。検査の中でソケットを塞いで直した。実行（agentflow）はその後に始めた。
- `runs` の比較は、同じチェックアウト同士でしか試さなかったので、置き場所の違いで落ちる欠陥に起動前に気づけなかった。
- `config` の比較は、初版では索引の作成に失敗していて、索引がある場合を通っていなかった。取り込みの前に直し、流し直した。
