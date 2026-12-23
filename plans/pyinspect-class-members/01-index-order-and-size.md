---
type: Plan Step
status: implementing-done
---

# Step 1: 索引の並び替えと、ファイルツリーの大きさの上限

## やること

索引で公開名をファイルツリーより前に置き、ツリーが大きいときは深いディレクトリから畳んで上限に収める。

## 読むべきファイル・実行推奨Grep

- 優先度 高: `tools/pyinspect/pyinspect_core/index.py` の `collapse_tests`・`format_file_tree`・`render_index`・`upsert_import_section` — 畳み方と節の並び
- 優先度 高: `tools/pyinspect/pyinspect_core/inspect.py` の `_write_index_file`・`_import_lines_from_index` — Import 節が最後にある前提の読み書き
- 優先度 中: `tools/pyinspect/tests/test_index.py` — ツリーの打ち切りと必須節のテスト
- Grep: `File tree|TREE_ENTRY_LIMIT`（`tools/pyinspect`・`tools/_plugin`）— 並びや上限に触れている説明

## 触るファイル

### 変更

- `tools/pyinspect/pyinspect_core/config.py` — ツリーの大きさの上限
- `tools/pyinspect/pyinspect_core/index.py` — 節の並びと、深さで畳む処理
- `tools/pyinspect/tests/test_index.py`
- `tools/pyinspect/README.md` — 「出力契約」の必須節の並びと File tree の説明

## 決定事項・注意点／落とし穴

| 決定                                                                                                                     | 理由                                                                                              |
| ------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------- |
| 並びは Metadata / Status / Recommended paths / Public surface / Large files / File tree / Import                         | 先に見る順にする。Import を最後に残すのは、その節の更新が「見出しより後ろをすべて置き換える」ため |
| ツリーの上限は 25,000 バイト（UTF-8）                                                                                    | numpy（23,887）は今のまま全部出て、大きく超える openai だけが畳まれる                             |
| 超えたら、残す深さを 1 段ずつ浅くし、上限に収まる最も深い段を使う                                                        | 先頭から打ち切ると、名前順で後ろのディレクトリが丸ごと見えなくなる。畳めば全体の構成が残る        |
| 畳んだ行は、テストと同じ `(collapsed: N files, M bytes)` の形にする                                                      | 読み方を増やさないため                                                                            |
| 深さで畳んだときは、節の先頭に、畳んだことと `tree/` を直接探せることを 1 行で書く                                       | 一覧に無いファイルを「存在しない」と誤解させないため                                              |
| 最も浅くしても収まらなければ、上限のバイト数に収まる行までで打ち切り、今と同じ打ち切りの行を付ける。2,000 件の上限も残す | 直下に大量のファイルがある配布物に備える。件数だけで切ると 25,000 バイトを大きく超える            |

- テストを畳んだ行がさらに上のディレクトリに含まれるときは、件数とバイト数を二重に数えずに足す。
- `Large files` は、深さで畳む前の一覧から作る。畳んだ後から作ると、深い場所の大きいファイルが消える。
- Recommended paths と Public surface は畳む対象に関係なく、今と同じ内容にする。

## ルール更新ポイント

- `tools/pyinspect/README.md` の「出力契約」。スキルは Step 4 で直す。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 1 TODO・1 コミット。
- **完了条件**: 上限以下なら畳まない、超えたら収まる最も深い段になる、最も浅くしても超えるときは上限のバイト数で打ち切る、件数とバイト数の合計が変わらない、深い場所の大きいファイルが Large files に残る、`--import` の結果が索引の作り直し後も残る、のテストがある。全件が通る。

## 計画との差分

- 「触るファイル」に無かった 2 つも変えた。`inspect.py`（深さを `tree/` から数えるため、接頭辞を `format_file_tree` に渡す）と `tests/test_inspect.py`（索引の作り直し後も Import が残ることと、Large files の結合テスト）。
- 上限の 25,000 バイトには、畳んだ旨の行と打ち切りの行も含める。
- 実測: openai 3.76.1 の索引は 152,550 → 21,682 バイト（ツリーは 256 行）。numpy 2.5.5 は畳まれない。
