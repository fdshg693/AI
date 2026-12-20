---
type: Plan Step
status: implementing-done
---

# Step 1: `build.py` を役割ごとに分ける

## やること

`agent-compat/hooks/agent-tooling/agent_tooling/hooks/build/build.py`（1239 行）を 4 つのモジュールに分け、続けて `build_all` を小さくする。フックを足すときに触るのが `entries.py` だけになるのが目的。

| モジュール      | 持つもの                                                                                                                                                                                                                          | import する相手      |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------- |
| `entries.py`    | `Entry` と `ENTRIES`                                                                                                                                                                                                              | なし                 |
| `inliner.py`    | `InlineError`、import の解決、名前の衝突の検査、PEP 723 の読み取り（`ScriptMetadata`・`read_script_metadata`）、`render_complete`、`assert_complete_contract`、成果物の先頭の定数（`SHEBANG`・`GENERATED_MARK`・`COPILOT_GUARD`） | なし                 |
| `hook_specs.py` | `HookSpec`・`AgentSpec`・`SeedFile`、`hook.yaml` の読み込みと検証（`load_hook_spec(s)`・`validate_specs`）、許可キーの定数                                                                                                        | `entries`・`inliner` |
| `build.py`      | カタログ、整形、書き出しと `--check`、`build_entry`、`build_all`、`main`                                                                                                                                                          | 上の 3 つ            |

`build_all` からは次を別の関数に出す。

- 期待する出力の一覧を作り、古い生成物を見つけて消す（`--check` ではエラーにする）
- `--check` で、整形した一時ファイルと今の成果物を比べる

## 読むべきファイル・実行推奨Grep

**今の契約を確認するため（優先度: 高）**

- 読む: `build.py` 全体
- 読む: `agent_tooling/hooks/AGENTS.md` — 「ビルド契約」と、フックを足す手順
- 読む: `tests/test_builder.py` — import している名前と、固定されている拒否条件

**パスの書き換え漏れを防ぐため（優先度: 中）**

- Grep: `build\.py|ENTRIES`（対象: `agent-compat/`・`maintenance/docs/`・`skills/plugins/`。`generated/` と各 `.claude/hooks/` は生成物なので除く）

## 触るファイル

- 新規: `agent_tooling/hooks/build/entries.py`・`inliner.py`・`hook_specs.py`
- 変更: `agent_tooling/hooks/build/build.py` — 残す部分だけにする。先頭の docstring も合わせる
- 変更: `tests/test_builder.py` — import 元を直す
- 変更: `agent_tooling/hooks/AGENTS.md`・`agent_tooling/hooks/agents/__init__.py` — `ENTRIES` の場所
- 変更（アンブレラ）: `maintenance/docs/hook-distribution.md`・`maintenance/docs/skill-tools-contract.md` — `ENTRIES` の場所
- 変更（`skills`）: `skills/plugins/cc-knowledge/skills/writing-hooks/SKILL.md` — `ENTRIES` の場所。`meta.version` も上げる

## 決定事項・注意点／落とし穴

| 決定                                                                 | 理由                                                                                                                             |
| -------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| `InlineError` は `inliner.py` に置き、例外だけのモジュールは作らない | `hook_specs.py` は `read_script_metadata` のためにどのみち `inliner.py` を import する。`entries.py` は `InlineError` を使わない |
| `assert_complete_contract` は `inliner.py` に置く                    | 検査する相手は `render_complete` の出力で、書き出しとは関係が無い                                                                |
| `validate_specs` と、インライン化の個々の関数は小さくしない          | 検査や場合分けが平らに並ぶだけ。ここは移動だけにする                                                                             |

注意:

- **`GENERATED_MARK` と、`catalog.json` の `generatedBy` の文字列を変えない。** どちらも `build/build.py` のパスを含む。変えると全生成物と、各リポジトリに入れたフックに差分が出る。起動するのは今後も `build.py` なので、内容も正しいまま。
- justfile は `build.py` をファイルとして直接起動する。`build/` が import の検索先の先頭に入るので、標準ライブラリや依存と同じ名前のモジュールを足さない（上の 3 つの名前は重ならない）。import は `agent_tooling.hooks.build...` の絶対形にする。相対 import は直接起動で失敗する。
- worktree で `build.py` を流すときは、その worktree の `agent-tooling` を `PYTHONPATH` の先頭に入れる。アンブレラの venv の editable はメインのチェックアウトを指すので、入れないと `ENTRIES` とインライナーだけメイン側のものが黙って使われる。`hooks/AGENTS.md` にも書く。
- `build.py` は直接起動すると `__main__` として読まれる。ほかのモジュールから `build.py` を import すると二重に読み込まれるので、依存の向きを上の表から逆にしない。
- `build_all` の処理の順序を保つ。古い生成物の検査 → エントリの生成 → seed → カタログ → 整形後の比較。順序が変わると、複数の不整合があるときに出るエラーが変わる。
- `--check` の一時ファイルは、比較が途中で失敗しても消す（今の `finally`）。
- `build/` はインライン化の対象外（`NOT_INLINABLE`）なので、モジュールを足しても成果物には入らない。

### 完了の確認

- `just generate-check` が通り、`just generate` の後も `generated/` の git 差分が 0。`agent_tooling/hooks/justfile` の同名のレシピからも起動できる。
- `just test` の失敗が、[着手前の 5 件](00-overview.md#着手前のテストの状態2026-12-21wsl)から増えていない。
- `just analyze` の「大きいファイル」（500 行超）から `build.py` が消える。`inliner.py` は 500 行を少し超える見込みだが、役割はインライン化 1 つなのでさらに分けない。

## ルール更新ポイント

- `agent_tooling/hooks/AGENTS.md`: フックを足す手順の `build/build.py` の `ENTRIES` を `build/entries.py` に直す。`build/` の 4 モジュールの役割を 1 行ずつと、worktree で流すときの `PYTHONPATH` の注意を足す。
- `maintenance/docs/hook-distribution.md`・`maintenance/docs/skill-tools-contract.md`・`writing-hooks/SKILL.md`: 同じ参照を直す。
- `inliner.py` が 500 行を超えていれば、`maintenance/docs/static-analysis.md` の「大きくてもそのままにするもの」に書く。

## 計画との差分

- 2026-12-21: 古い生成物の削除・検査と、スクリプトの差分検出・一時ファイルの掃除がテストで固定されていなかったので、`tests/test_builder.py` に 2 件足した。分割前の `build_all` でも通る。コミットは 1 つ増えて 3 つ。
- 結果: `just test` の失敗は着手前と同じ 5 件、`generated/` の差分は 0。行数は `build.py` 296・`entries.py` 181・`hook_specs.py` 282・`inliner.py` 530。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 2 コミット（モジュールへの移動と文書の更新／`build_all` の分割）。`agent-compat` の中でコミットし、`writing-hooks` は `skills` の中で別にコミットする。アンブレラの文書はポインタの更新と一緒にコミットする。
