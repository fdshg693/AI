---
type: Plan Step
status: implementing-done
---

# Step 02: 作業用クローンと機械判定（ゲート）

## やること

- AI を呼ばない土台を作る。使い捨てクローンの作成・巻き戻し・片付けと、差分を渡すと合否と理由を返すゲート。
- ゲートだけを単独で起動できるようにする。後でコミットを監査するときにも同じものを使う。
- 良い変更と悪い変更の見本を用意し、ゲートの合否が期待どおりになることをテストにする。
- agentflow の claude コアに、書き込みを指定した範囲に限る機能を足す。

### ゲートの検査

速いものから順に流し、最初の不合格で止める。

| 検査           | 不合格にするもの                                                                                                                                  |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| 範囲           | 仕様に挙げていないファイルの変更、`scope.toml` の対象外への変更、クローンの外への書き込み（コアで拒否し、元のチェックアウトの状態も前後で比べる） |
| ごまかし       | `noqa`・`type: ignore`・skip・xfail の追加、解析の除外や whitelist・しきい値・lint 設定の変更                                                     |
| テストの保護   | リファクタ中のテストの変更（下の例外を除く）、収集されるテスト数の減少                                                                            |
| 形             | ruff format・ruff check、TS/JS の型検査と整形、プログラムが再生成しても残る生成物のずれ                                                           |
| 外から見える形 | 公開関数の名前・引数、CLI のヘルプ、設定キーの変化。仕様で認めた内部向けのものは除く                                                              |
| 振る舞い       | 対象パッケージと、それを使うパッケージのテストの失敗                                                                                              |
| 守りの強さ     | 変更する関数が変更前のテストで実行されていない、わざと入れた不具合をテストが見逃す                                                                |
| 指標           | 下の基準を満たさない、解析の一部が失敗した・飛ばされた                                                                                            |

### 指標の基準

比べるのは変更前後の同じ範囲（変えたファイルと、新しくできたファイル）。

- **複雑度の候補**: 狙った指摘が消え、新しい指摘が 1 件も増えず、しきい値を超えた分の認知的複雑度の合計が減る。
  - これだけでは「2 つに切っただけ」も通る（複雑度 31 の関数を機械的に分けると 16 と 15 になり、超過分は 16 から 1 に減る）。範囲全体の複雑度の総和、関数の数、引数の数も比べ、総和が減らないものはレビューで「分けた関数が単独で意味を持つか」を必ず判定する。
- **未使用・重複・循環・bug-risk などの候補**: 狙った指摘が消え、新しい指摘が増えず、超過分も増えない。超過分の減少は求めない。
- **設計の候補**: 新しい指摘が増えず、しきい値を超えた分の複雑度も増えない。設計が良くなったかはレビューで判定する。
- 改善の最小幅は、見本と Step 01 の結果から決めて `gate.toml` に置く。基準が端末ごとに変わらないよう、追跡するファイルにする。

## 読むべきファイル

**再利用するため（優先度: 高）**

- `workflow/.claude/skills/agentflow-dogfood/scripts/dogfood.py` — 検証コマンドの組み立てと、環境変数の扱い
- `maintenance/scripts/analysis/`（`__main__.py`・`findings.py`・`score.py`・`collectors/lizard.py`） — 前後の比較に使う出力
- `maintenance/scripts/repo_git.py`・`maintenance/scripts/check/run_workspace_tests.py`

**規約を確かめるため（優先度: 中）**

- `maintenance/docs/static-analysis.md` の「誤検知の扱い」と「大きくてもそのままにするもの」
- `maintenance/docs/uv-workspace.md`・`maintenance/docs/tool-conventions.md`・`maintenance/docs/justfile-conventions.md`
- `maintenance/scripts/precommit/__main__.py` — コミット時に再生成・検査されるもの

## 触るファイル

- `maintenance/auto-refactor/pyproject.toml`・`AGENTS.md`・`CLAUDE.md`・`README.md`（新規）
- `maintenance/auto-refactor/scope.toml`（新規） — 対象外のパスと理由、パッケージとテストの起動方法の対応
- `maintenance/auto-refactor/gate.toml`（新規） — 指標の基準
- `workflow/agentflow/src/agentflow/common/interface.py`・`common/run.py`・`cores/claude/`（変更） — 書き込み範囲の制限とテスト、`AGENTS.md`
- `maintenance/auto-refactor/auto_refactor/`（新規） — クローン、計測、ゲート
- `maintenance/auto-refactor/tests/`（新規） — 小さな一時リポジトリを使ったテストと、良い・悪い変更の見本
- `pyproject.toml`・`uv.lock`（変更） — workspace のメンバーに追加

## 決定事項・注意点

- クローンは `~/.local/share/auto-refactor/<campaign-id>/` に作る。サブモジュールは、`submodule init` のあと `submodule.<path>.url` をローカルのパスに差し替え、`submodule update` にだけ `-c protocol.file.allow=always` を付ける。依存は `uv sync --all-packages --all-groups --all-extras --locked` と `pnpm install --frozen-lockfile` で入れる。push 先は無効な値にし、誤って push できないようにする。
- クローン元の未コミットの変更は入らない。起動時に、入らないものを表示する。
- 検査は、クローンの中のスクリプトを、`analysis` グループまで入れたクローンの venv で動かす。既存の検査は自分の位置からルートを決めるので、起動側のものを使うと元のチェックアウトを検査してしまう。起動側の venv では、循環 import の検査も黙って飛ばされる。
- 変更された検査で自分を合格させないため、`maintenance/scripts/` と設定は対象外にし、検査の前に基準のコミットから変わっていないことを確かめる。
- テストは `run_workspace_tests` では足りないので、起動方法の対応表（`scope.toml`）を使って自前で並列に流す。対象の一覧と起動方法は [調査結果](progress/01-research-results.md#c-テストで守られている範囲)。次を守る。
  - グループごとに、リポジトリの外の**実パス**（`/var` ではなく `/private/...`）を `TMPDIR` に渡す。共有すると `agent-tooling` が並行時に落ち、リンクのパスだと `gdevdocs` が落ち、リポジトリの中だと「git の外」を試すテストが落ちる。
  - `CLAUDE*` の環境変数は外す。
  - 長いグループをファイルで分けるときは、`agent-tooling` を除く（個別に渡すと conftest のフィクスチャが見つからない）。
- 「守りの強さ」は、対象の関数だけを変える小さな自作で調べる。変異ごとにパッケージの写しを作り、`PYTHONPATH` で写しを先に読ませる。変異は最大 20 個ほどに絞る。生き残りには、元と同じ意味になる変異も混ざるので、1 つでも残れば不合格とはせず、割合の基準を `gate.toml` に置いて生き残りをレビューに渡す。
- テストがまったく通らない関数が 3 割あり、`skills/`・`templates/` に多い。最初はテストのあるパッケージを優先する。
- 解析は index にあるファイルだけを見るので、計測の前にクローンの中でステージする。
- 生成物は、編集のあとにプログラムが再生成し、範囲の検査の例外として同じコミットに含める。版上げと `uv.lock` は 1 件ごとには行わず、取り込みのときに 1 回だけ行う。
- 書き込み範囲の制限は `protected_paths` では代用できない。保護したファイルは読むことも拒否され、同じ名前の別のファイルも止まる。テストも、読めるまま書き込みだけを拒否する。
- テストの変更禁止の例外は、import 先と patch の差し替え先の書き換えだけ。仕様に挙げた場合に限り、アサーションの変更は認めない。
- 起動前から落ちるテストと揺れるテストは、基準値として記録する。揺れるテストしか守りが無い対象は扱わない。
- 最初から対象外にするもの: 自動リファクタ自身、`maintenance/scripts/`、`workflow/agentflow/`、生成物と意図的な複製、static-analysis で「そのまま」と決めたもの、進行中・着手前のプランが触る場所（`cline-adapter-split`・`classify-rollup-cleanup`・`agent-mailbox-issues-and-crud`・`ai-logs-serverless`・`repo-learning-coach`）。プランが終わったら外す。起動時に `plans/` の status を読み、一覧に無い進行中のプランがあれば警告する。
- `intentional-copy` は直さない。片方だけを変えて複製同士をずらすのも不合格にする。
- Windows 用など、この Mac でテストが動かないコードは対象外にする。
- 巻き戻しと片付けは、目印のあるクローンの中だけで動くようにする。

## 計画との差分

詳しくは [実装メモ](progress/02-implementation-notes.md)。

- TS/JS は「守りの強さ」を測る手段が無いので、コードの変更は不合格にする（解析の指摘 398 件のうち 32 件が TS/JS）。
- 不具合を入れるときの写しは、パッケージではなくクローン全体にした。リポジトリのルートを探すテストが動かないため。
- 「形」は、変更前より悪くなったときだけ不合格にする。今も整形や ruff に通らないファイルがあるため。
- 目印・計測のキャッシュは、クローンの外側（`<id>/`）に置き、クローン本体は `<id>/repo` にした。
- `templates/`・`experiments/`・`SKILL.md` も対象外にした（コピーして使う見本・記録・版上げが要るもの）。

## ルール更新ポイント

- `maintenance/auto-refactor/AGENTS.md` に、判定の基準を変えるときは見本も足す、という規則を書く。
- `check/run_workspace_tests.py` は workspace のメンバーを自動で拾うので、CI の変更は要らない見込み。追加後に確かめる。

## 進め方

メインが進める。コアの拡張、クローン、計測、ゲートの順に、それぞれテスト込みで 1 つの TODO。完了条件は、悪い変更の見本がすべて想定した検査で止まり、良い変更の見本がすべて通ること。
