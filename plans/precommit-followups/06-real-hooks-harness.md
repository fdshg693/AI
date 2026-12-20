---
type: Plan Step
status: implementing-done
---

# Step 6: 本物のフックのハーネスを常設し、02〜05 を両 OS で確かめる

> [00-overview.md](00-overview.md) の続き。01〜05 の完了後に行う（01 は移す前の `rough/real-hooks.py` を使う）。

## やること

`plans/precommit-followups/rough/real-hooks.py` はプランの完了後にフォルダごと消える。`maintenance/scripts/tests/real_hooks.py` へ移し、02〜05 で足した動き（`uv.lock` がポインタ更新のコミットに入る、`CATALOG.md` が同じコミットに入る、deinit したサブモジュールで `local-configs-check` が通る、汚れた gitlink をラッパーが止める）のケースを足して、Linux（WSL）と Windows で全ケースを流す。

## 読むべきファイル・実行推奨Grep

**ハーネスの今の形を確かめるため（優先度: 高）**

- 読む: `plans/precommit-followups/rough/real-hooks.py` — `setup()`（clone・上書き・`uv sync`・`pnpm install --offline`・`lefthook install`）、`reset()`、`CASES` の集め方、`AI = parents[3]`（置き場所が変わると段数が変わる）
- 読む: `maintenance/scripts/tests/test_precommit_boundary.py` — pytest で回る境界テストとの棲み分け（あちらは削った lefthook 設定、こちらは本物の設定）

**置き場所の規約を確かめるため（優先度: 中）**

- 読む: `maintenance/scripts/AGENTS.md` — `tests/` に pytest でないスクリプトを置いてよいか。置けないなら `maintenance/scripts/check/` など規約に合う場所にする
- 読む: `pyproject.toml` の pytest 設定 — `real_hooks.py` が `test_` で始まらないので収集されないことの確認

## 触るファイル

### 新規

- `maintenance/scripts/tests/real_hooks.py` — `rough/real-hooks.py` を移したもの。`AI` の段数、docstring の使い方を直し、下の Windows 対応と 02〜05 のケースを足す

### 変更

- `maintenance/docs/lefthook-automation.md` — ハーネスの使い方を 1 段落足す
- `maintenance/scripts/AGENTS.md` — `tests/real_hooks.py` が pytest でない手動のスクリプトであることを足す
- `plans/precommit-followups/rough/real-hooks.py` — 削除（移したので）

## 決定事項・注意点／落とし穴

| 決定                                 | 理由                                                                                                                    |
| ------------------------------------ | ----------------------------------------------------------------------------------------------------------------------- |
| ハーネスは CI で流さない（手で流す） | 全サブモジュールの clone・`uv sync`・`pnpm install` をするので重い。CI の境界は `test_precommit_boundary.py` が受け持つ |
| ハーネスの上書き（overlay）は残す    | 未コミットの `maintenance/` と `lefthook.yml` の変更を流せるので、フックを変えるたびに使える                            |

- 02 のケース（`pointer_uv_lock*` の 4 つ）は `rough/real-hooks.py` に追加済み。移すだけでよい。ポインタ更新のコミットは `reset()` で戻らず残るので、`touch_tool()` は実行ごとに違う内容を書く
- 03 のケース（`submodule_skill_commit`・`catalog_hand_edited`・`catalog_with_parallel_generate`）も `rough/real-hooks.py` に追加済み。移すだけでよい
- 04 のケース（`not_checked_out`）も `rough/real-hooks.py` で期待値を直し済み。移すだけでよい
- 02 のケースはネットワークが無いと `uv lock` が失敗しうる。`uv lock` が要るケースだけ、失敗時に「ネットワーク不通」と分かる出し方にする
- Windows 対応（01 で判明。フックではなくハーネス側の問題）:
  - `read_text()`・`write_text()`・`subprocess.run(text=True)` に `encoding="utf-8"` を明示する。今は `python -X utf8` で起動しないと cp932 で落ちる。`PYTHONUTF8` を環境変数で渡す形にはしない（フックの子プロセスに引き継がれ、フック側の文字コードの不具合を隠す）
  - 2 回目の `--setup` の `shutil.rmtree` は、読み取り専用の git オブジェクトで `PermissionError` になる。`onexc` で書き込み可にしてやり直す
  - 作業場所が長いと `Filename too long` で clone が落ちる。短い絶対パスを使うことを docstring に書く（39 文字の作業場所では通り、78 文字では落ちた）
- 01 では Windows で落ちたケースは無かった。ここでは 02〜05 の変更後に全ケースを流し直す
- ハーネスの上書き（overlay）は `git diff -- lefthook.yml maintenance` だけを写す。サブモジュールの変更は、clone 元でコミットし、アンブレラのポインタも更新してから流す（上書きに足すなら、サブモジュールの差分も写す形にする）
- `test_precommit_boundary.py`・`test_build_skill_tools_help.py`・`test_skills_plugin_index*.py` は、Windows では子プロセスの出力の文字コード（cp932 と UTF-8）で落ちる（02 より前からの問題。WSL では通る）。ハーネスの Windows 対応と合わせて直すかを決める
- 02 の後は、`snap()` で `uv.lock` を不変の確認から外している扱いをやめ、「サブモジュールのコミットで `uv.lock` が変わらない」ことを確かめる
- 05 のケースはラッパー（`commit.py`）経由で流す必要がある（終了コード 2 と `コミットに入るサブモジュールが汚れている` を確かめる）。既存の `umbrella_pointer_dirty_submodule` は生の `git commit` のまま残す。ほかのケースは生の `git commit` なので、ケースの書き方が違う

## 実行中に判明した変更

- 01〜04 のケースは `rough/real-hooks.py` に入っていたので、足したのは 05 の `wrapper_dirty_submodule` だけ（全 29 ケース）
- `catalog_with_parallel_generate` は、触るファイルが OS で変わっていた。`common/rules.py` に固定し、agent-tooling の生成物が未ステージで残ることを期待値にした（02〜05 とは別の、以前からの動き）
- Windows で落ちていた pytest 4 ファイルも直した。原因は文字コードのほかに、フックに渡す Python のパスの `\` と CRLF もあった。直したのはテストだけ
- 詳細: [progress/06-implementation-notes.md](progress/06-implementation-notes.md)

## ルール更新ポイント

- `maintenance/docs/lefthook-automation.md`: 「フックを変えたら `maintenance/scripts/tests/real_hooks.py` で本物の設定のまま流せる（使い方と所要時間）」を足す

## 進め方

- **実行主体**: 移設とケースの追加、Linux での実行はメインのエージェント。Windows での実行はユーザーか、Windows の実機で動くエージェント。
- **TODO化**: 「移設」「02〜05 のケース追加」「Linux で全ケース」「Windows で全ケース」の 4 項目。
