---
type: Plan Step
status: implementing-done
---

# Step 4: 反復ごとの検証と、失敗のプロンプト注入（`--verify`）

> [03-commit-step.md](03-commit-step.md) の続き。

## やること

`--verify "<コマンド>"`（複数回指定可）を付けたとき、各反復のエージェント実行の後で、アプリが workdir を cwd にしてコマンドを順に実行する。終了コードと出力の末尾を実行ディレクトリに残し、コミットのトレーラ `Verify:` に結果を入れる。失敗したら、出力の末尾を次の反復のプロンプトの最後に「前回の検証結果（失敗）」として足す。前進判定は変えない。

## 読むべきファイル・実行推奨Grep

**差し込む場所を確認するため（優先度: 高）**

- 読む: Step3 後の `wrapper/common/loop.py` — 検証はコミットの前（本体は `_iterate` の `# Step4 の検証はここ` の位置）。トレーラ `Verify:` は `_commit()` の trailers の dict に足す（値が None のトレーラは `git_step.build_message` が省く）。次の反復の `IterationCall.prompt` に足す位置（`prepare` の戻り値を受けた直後）
- 読む: `wrapper/workflows/todo_runner/todo_runner.py` の `build_prompt` — 引継ぎ事項の区切り（`---`）の書き方に揃える

**検証コマンドの決め方を確認するため（優先度: 高）**

- 読む: アンブレラの `pyproject.toml` の `[tool.pytest.ini_options]`（`--import-mode=importlib`）と `[tool.ruff]` — リポジトリの外の worktree で pytest・ruff を動かすと、この設定が見つからない。同名のテストモジュール（各ワークフローの `test_output.py`）がぶつかる
- 読む: `../maintenance/lefthook/submodule.yml` の check 群 — `--no-verify` で飛ばした分のうち、verify で代わりに走らせるもの（ruff の format/check で足りるか）

## 触るファイル

### 新規

- `wrapper/common/verify.py` — コマンドの実行（`shlex.split`、シェルを通さない、cwd = workdir、タイムアウト）、結果（コマンドごとの終了コード・所要時間・出力の末尾）、プロンプトに足す文の組み立て
- `wrapper/common/test_verify.py` — 成功・失敗・タイムアウト・複数コマンド（最初の失敗で止める）・出力の切り詰め

### 変更

- `wrapper/common/cli.py` — `add_loop_args` に `--verify`（`action="append"`）と `--verify-timeout`（秒。既定 600）
- `wrapper/common/loop.py` — `run_loop()` に `verify: tuple[str, ...]` と `verify_timeout` を足す。反復の後に実行し、結果を `RunRecorder` とコミット（トレーラ）に渡し、失敗なら次の反復のプロンプトに足す
- `wrapper/common/run_record.py` — 反復ディレクトリに `verify.json` と `verify.log`（全出力）。`runs.py`（Step2）は `verify.json` のキー `ok`（bool）と `tail`（出力の末尾）を読む。ファイル名は `run_record.VERIFY_FILE`
- `wrapper/runs.py` — `show` の表に検証の pass/fail、`--iteration` で出力の末尾
- `wrapper/workflows/todo_runner/todo_runner.py` / `todo_detail_runner/todo_detail_runner.py` — フラグを `run()` に通す
- `wrapper/workflows/test_contract.py` — `_LOOPS` に「失敗した検証の出力が次の反復のプロンプトに入る」「成功なら入らない」
- `wrapper/workflows/todo_runner/AGENTS.md` / `todo_detail_runner/AGENTS.md` — `--verify` の説明

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                                                                                          | 理由                                                                                                                                                                                                                      |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 検証はアプリが実行し、エージェントにはシェルを見せないまま                                                                                                                                                                                                                                    | 「プロンプトにシェルを使わないと書く」既存の方針（[wrapper/AGENTS.md](../../workflow/wrapper/AGENTS.md)）を崩さない。コマンドを決めるのは人（スキルのスクリプト）                                                         |
| 1 反復の順序は エージェント → 成功なら `after_run` → `after/` の写し → 検証 → コミット → 異常終了の判定 → 前進判定（Step1 で組み替えた順序）                                                                                                                                                  | コミットのトレーラに検証結果を入れられる。`todo_detail_runner` でも todo.json の反映後に検証・コミットする。異常終了の回も検証して記録する                                                                                |
| 検証コマンドが作業ディレクトリのファイルを書き換えてもよい（例: `ruff format`）。書き換えは直後のコミットに入る                                                                                                                                                                               | `--no-verify` で飛ばした lefthook の整形の代わり。`ruff format --check` を検証にすると、ruff を実行できないエージェントに毎回整形を直させることになる                                                                     |
| 検証コマンドへの環境変数は、コマンドの先頭に `env KEY=VALUE` を付けて渡す（`--verify` に別の口は作らない）                                                                                                                                                                                    | シェルを通さないので `KEY=VALUE cmd` の形は使えない。`env` なら `shlex.split` のままで渡せる                                                                                                                              |
| 失敗の注入は `run_loop` が `IterationCall.prompt` の末尾に足す（ワークフローの `build_prompt` は変えない）                                                                                                                                                                                    | 2 ワークフローで同じ振る舞いにできる。プロンプトに入れた文は `iterations/NN/prompt.md`（Step1）に残るので、注入されたことも記録から分かる                                                                                 |
| 注入は直前の反復の失敗だけ。出力は末尾 60 行・4000 文字まで                                                                                                                                                                                                                                   | 古い失敗を持ち越すと、直ったあとも直そうとする。安いモデルのコンテキストを圧迫しない                                                                                                                                      |
| 検証の失敗では実行を止めず、前進判定にも使わない（まず記録と注入だけ）                                                                                                                                                                                                                        | ラフプランの方針。止め方は 1 回目の findings（Step6）を見て決める                                                                                                                                                         |
| `--verify-timeout` の既定は 600 秒（コードに持つ）                                                                                                                                                                                                                                            | モデル以外の上限値はコードに既定を持ってよい（[coding-conventions](../../workflow/docs/coding-conventions.md) §1）。超えたら失敗として記録する                                                                            |
| リポジトリの外の worktree で動かすコマンドは、アンブレラの設定を明示する。例: `uv run --project <umbrella> pytest <worktree>/wrapper -q -x -c <umbrella>/pyproject.toml --rootdir <worktree>`、`uv run --project <umbrella> ruff check --config <umbrella>/pyproject.toml <worktree>/wrapper` | 上の pytest・ruff の設定が見つからない問題。組み立てはスキルのスクリプト（Step5）が持ち、`run_loop` はコマンドの中身を知らない。実際に通るかはこのステップの最後に worktree で確かめ、通った形を Step5 のスクリプトに書く |

- **editable インストールの罠**: アンブレラの venv には `automation`・`issue_to_pr` などが editable で入っていて、メインのチェックアウトを指す。worktree 側のテストを `uv run --project <umbrella> pytest <worktree>/automation` で実行すると、エージェントが直した worktree 側ではなくメインのチェックアウトのコードを import する。`env PYTHONPATH=<worktree>/<pkg> ...` を前に付けて worktree 側を優先させる（wrapper は `packages = []` で conftest が `sys.path` に入れるので不要）。どのパッケージにどの `PYTHONPATH` が要るかは、このステップの最後に `python -c "import automation; print(automation.__file__)"` で確かめ、Step5 のスクリプトに書く。
- Windows は対象外（このプランは macOS で回す）。`shlex.split` の POSIX モードは Windows のパスの `\` を壊すので、Windows で使うときは別途直す。
- **隠れたリスク**: 検証コマンド（pytest）はエージェントが書き換えたコード（`conftest.py` を含む）を、ユーザーの権限で実行する。つまり `--verify` を付けると、エージェントは間接的に任意のコードを実行できる。ドッグフーディングは使い捨ての worktree・自分のリポジトリ・安いモデルの範囲で使い、`AGENTS.md` に明記する。強い隔離が要るなら claude-docker で動かす（今回はやらない）。
- 出力に秘密情報が出るコマンドは渡さない（`verify.log` は gitignore の `logs/` 配下だが、プロンプトに入る）。

## 実行中に判明した変更

- `--verify-timeout` はコマンドごとの秒数。タイムアウトは `start_new_session` で作ったプロセスグループごと止める（`uv run` → pytest の孫が出力のパイプを握って戻らないため）
- 起動できないコマンド（見つからない等）も失敗として記録する。`--verify` の文字列は `check_args` で `shlex.split` し、分けられなければ起動時に引数エラー
- トレーラ `Verify:` の値は `pass (<コマンド数>)` / `fail (<何番目>/<実行数>: <終了コード N・タイムアウトなど>)`。`verify.json` にはコマンドごとの `command` / `exit_code` / `duration_s` / `timed_out` / `error` と `timeout_s` / `duration_s` も入れた。`runs.py show -i N` はコマンドごとの結果と `verify.log` の場所も出す
- `verify` は recorder が無くても動く（記録だけ飛ばす）。`commit` と違って recorder を必須にしない
- worktree での確認（2026-12-02）: ruff の 2 コマンドと `PYTHONPATH` による worktree 側の import は計画どおり通った。pytest は `cores/cline/test_cline_core.py::test_missing_node` だけ落ちる（worktree に cline ブリッジの `node_modules` が無い）ので `--deselect` を足した。通った形は [05-dogfood-skill.md](05-dogfood-skill.md) の決定事項に反映

## ルール更新ポイント

- `wrapper/common/AGENTS.md`: ファイル一覧に `verify.py`
- `wrapper/workflows/todo_runner/AGENTS.md` / `todo_detail_runner/AGENTS.md`: `--verify` / `--verify-timeout`、失敗の注入、上の「隠れたリスク」を 1〜2 行
- `wrapper/AGENTS.md`「実行記録」節: `verify.json` / `verify.log`。「機能 → 置き場所」の表: 反復ごとの検証 → `common/verify.py`。`cli.py` の行のオプション一覧に `--verify` / `--verify-timeout`

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「`verify.py` とテスト」「`run_loop` / CLI / 2 ワークフローへの配線と契約テスト・`runs.py`・ドキュメント」の 2 項目。最後に、一時的な worktree で上の pytest・ruff のコマンドが通るか、editable のパッケージで worktree 側が import されるかを確かめ、結果を Step5 の「決定事項」に反映する。
