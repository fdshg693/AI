# Step 6 実装メモ（agentflow への FB）

`workflow` サブモジュールのコミット。agentflow は最初のコミットで 0.2.0 に上げ、以降は pre-commit がコミットごとにパッチを上げて 0.2.4 になった（`[git]` の表が入ったのは 0.2.2）:

| TODO                                            | コミット  |
| ----------------------------------------------- | --------- |
| (1) 停止時の表示と run の結び付け               | `2293cba` |
| (2) 検証まわり（VERIFY 列・`--require-verify`） | `c64436e` |
| (3) `--commit` の接頭辞                         | `c96e822` |
| (4) planner の model                            | `53d8083` |
| (5) `agentflow-cli` スキル（1.1.0）             | `14b3bf8` |
| `[git]` を足した版の記述の訂正                  | `c0ec51f` |

## 検証

- `uv run pytest workflow/agentflow`: 484 passed, 4 skipped（着手前は 452 passed）。
- Biome の回避策は、使い捨てのフォルダに `@biomejs/biome@2.6.11` を入れて確かめた。`biome.json` の `files.includes` に `"!**/todo.json"`・`"!**/RESULT.json"` を足すと、`biome ci` の整形エラーからこの 2 ファイルが消えた。警告だけの `biome lint` は終了コード 0 で、`--error-on-warnings` を付けると 1 になった。
- 5 のプロンプト変更が haiku の planner の振る舞いを変えるかは、実 API で確かめていない（ユーザーの判断で行わなかった。課金あり）。単体テストは、プロンプトの文面とモデルの不一致の表示だけを確かめる。

## 実装中の判断

- 2 の「直前の run」は `RunRecorder.start()` で探す。`todo.json` が無い・全完了・壊れているときは探さない。`stop_reason` が null（実行中・強制終了）の記録も「all_done 以外」として候補に入る。
- 3 の失敗コマンドは、`verify.json` の `commands` の中で `exit_code` が 0 でない最初のもの（タイムアウト・起動できないものは `exit_code` が null なので当たる）。
- 5 の `configured_models` は、`--model` を付けた実行では null。設定から決められないコンポーネント（上限が無いなど）は省く。
- 6 の `--require-verify` で起動時点の全完了のときだけ、検証を 1 回走らせる。`--require-verify` が無ければ今までどおり検証せずに 0 で終わる。
