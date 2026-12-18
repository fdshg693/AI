# Step 4: 未使用のコード

## 前後の件数（`just analyze`、2026-12-18）

| ツール・ルール         |  開始時 | 完了時 |
| ---------------------- | ------: | -----: |
| knip unused-export     |      77 |      0 |
| knip unused-type       |      17 |      0 |
| knip unused-dependency |       2 |      0 |
| vulture                |      31 |      0 |
| ruff F401・F841        |       6 |      0 |
| **合計**               | **133** |  **0** |

ほかのカテゴリの件数は変わっていない（complexity 931・duplication 100・dependency 13・bug-risk 7・simplification 6）。agentflow の 4 実行で 94 件、残りは手で直すか誤検知として外した。

## 133 件の内訳

| 扱い                                                  | 例                                                                                                              |
| ----------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| `export` だけを外した（同じファイルの中で使っている） | knip の unused-export・unused-type の大半                                                                       |
| 定義ごと消した                                        | `findSectionStartingWith`・`MODEL_URL_TEMPLATE`・`LIMIT_REASONS`・`ACCESSES`・`is_action`・`REQUIRE_PATHS` など |
| 誤検知として whitelist・無視の一覧に足した            | TypedDict のフィールド・上書きで決まっている引数・テストデータの名前                                            |
| 再 export だと明示した                                | `aim_cli.AimPricingError`（`__getattr__` で公開する名前）                                                       |
| 依存を外した                                          | pwdo・pwq の `tsx`                                                                                              |

- `REQUIRE_PATHS` は README に設定として書いてあったが、どこも読んでいなかった。定数と説明の両方を消した（`paths` は常に必須のまま）。
- aim2 の provider の default export は「実行時に名前で読む」可能性の注記付きだったが、`registry.ts` はクラスを直接使うので消した。
- `interactive-cli-wrapper` の `exit_status` は、公開クラス `InteractiveSession` の API なので残した。

## 検証の組み方

- worktree には `node_modules` が無い。パッケージを一時フォルダに写し、既存の `node_modules` をリンクして `tsc` と `node --test` を流すスクリプトを `--verify` に渡した。admin-web だけはスクラッチに `pnpm install` した。
- aim2 の `tsc` は前から 1 件落ちるので、その 1 件だけを許し、新しいエラーが出たら fail にした。

## 4 実行の比較

どれも `stop_reason: all_done`、毎反復 1 タスク完了、対象の解消 100%、表に無い変更なし。

| 実行（findings）                                                                                     | モデル | 件数 | ファイル | 反復 | トークン |    費用 | 所要 | 検証の fail | 手直し |
| ---------------------------------------------------------------------------------------------------- | ------ | ---: | -------: | ---: | -------: | ------: | ---: | ----------: | ------ |
| [unused-mcps](../../../workflow/agentflow/dogfood/findings/20261218T070229Z-todo_runner-a36d.md)     | sonnet |   13 |        9 |    4 |  179,840 | $0.2513 | 1:42 |           1 | なし   |
| [unused-tools](../../../workflow/agentflow/dogfood/findings/20261218T071040Z-todo_runner-471d.md)    | sonnet |   24 |       15 |    5 |  224,305 | $0.3538 | 1:47 |           0 | なし   |
| [unused-browser](../../../workflow/agentflow/dogfood/findings/20261218T070228Z-todo_runner-7548.md)  | terra  |   42 |       17 |    7 |  972,356 |       — | 7:25 |           0 | なし   |
| [unused-workflow](../../../workflow/agentflow/dogfood/findings/20261218T070421Z-todo_runner-4f46.md) | terra  |   15 |        4 |    3 |  501,432 |       — | 3:36 |           0 | なし   |

- 検証の fail 1 回は、前からある不安定なテスト（`test_quiz_gate.py`）で、変更とは無関係。
- 精度に差は無かった。1 反復あたりのトークンは sonnet 約 45k、terra 約 147k（Step 3 と同じ傾向。terra の値はキャッシュの読み取りを含む）。
- 所要時間は実行ごとに検証の長さが違い、2 本を同時に走らせた時間もあるので、モデルの速さの比較には使えない。

## 検証

- 取り込み後に aim2・openrouter・openrouter-site・cline ブリッジのテスト、pwdo・pwq・openrouter・openrouter-site の型検査がすべて pass。skills-site は node を直接呼んで 40 pass（`pnpm run` は、その端末で `mise.toml` が未 trust のため起動しない）。
- agent-tooling 564 passed、`maintenance/scripts` 215 passed、templates のスターターの検査 0 errors。フックは作り直して `just hooks-update`・`just sub-agent-hooks-update` を流した。
- `tsx` を外したあと、pwdo・pwq の `tsup` のビルドと `--help` を一時コピーで確かめた。
