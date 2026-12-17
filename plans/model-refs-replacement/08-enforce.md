---
type: Plan Step
status: implementing-done
---

# Step 8: 古い世代の退役登録と、pre-commit・CI での検査

## やること

Step3〜6 で置き換えた古い世代を `retired` に足し、退役 ID が 0 件であることを確かめてから、pre-commit に `check_model_refs --staged` の Task を足し、`umbrella-check.yml` の `--warn-only` を外す。

## 読むべきファイル・実行推奨Grep

**検査の仕組みを確認するため（優先度: 高）**

- 読む: `maintenance/scripts/precommit/__main__.py` — `Task` の `call`（`none`/`argv`/`list` しか無く、`--staged` のような引数を渡す方法が無い）・`umbrella_only`、`local-configs-check` の Task（全ファイル `("**",)` を対象にしている例）
- 読む: `maintenance/scripts/check/check_model_refs.py` — `--staged` の挙動（退役 ID だけを報告）
- 読む: `.github/workflows/umbrella-check.yml` — `check_model_refs --warn-only` の行（55 行目付近）

**影響範囲を確認するため（優先度: 中）**

- 読む: `maintenance/docs/lefthook-automation.md` — pre-commit のジョブ一覧の書き方
- 読む: `maintenance/scripts/repo_git.py` の `scoped_staged_files()` — `PRECOMMIT_ORIGIN` でコミット元のリポジトリのステージを読む。`maintenance/lefthook/submodule.yml` は既に `precommit-check` を走らせるので、`umbrella_only` を付けなければサブモジュールのコミットでも動く

## 触るファイル

### 変更

- `registry/models.yaml` — `retired` に古い世代（Step1 の仕分けから見た候補: `gpt-4o*`・`gpt-5-mini`・`gpt-5-nano`・`gpt-5.6-*`・`claude-3*`（Step2 で検出パターンを足した前提）・`claude-sonnet-4-*`・`claude-haiku-4-*`・`gemini-2.5-*`・`z-ai/glm-5.3-flash`・`cline-pass/glm-5.2`・`cline-pass/minimax-m3`・`cline-pass/kimi-k3`・`minimax/minimax-m3`。最終的な一覧は Step3〜6 で置き換え終えたものに限る）と後継・理由
- `maintenance/scripts/precommit/__main__.py` — `check.check_model_refs --staged` の Task。`Task.call` に引数を渡す呼び方を足す（例: `call="args"` と `args=("--staged",)`）か、`check_model_refs` に `--staged` で呼ぶ入口関数を足す。グロブは `("**",)`。docstring のチェック Task 一覧も更新
- `maintenance/docs/lefthook-automation.md` — 上のジョブの説明
- `.github/workflows/umbrella-check.yml` — `--warn-only` を外し、このプランを指すコメント（52 行目付近）も消す
- `maintenance/scripts/AGENTS.md` — `check_model_refs.py` の説明の「CIは`--warn-only`」
- `maintenance/docs/model-selection.md` — 「実行の場所」節（CI がエラーになったこと、pre-commit で止まること）と、「新しいモデル・ツールを足すとき」の手順の順序

## 決定事項・注意点／落とし穴

| 決定                                                                                                                | 理由                                                                                                                 |
| ------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `retired` に足したら、その場で `just models-check`（`--warn-only` 無し）が 0 で終わることを確かめてからコミットする | CI の `--warn-only` を外すコミットと同時に赤くならないようにする                                                     |
| 未登録 ID をエラーにするオプションは今回は足さない                                                                  | ラフプランの方針。件数が十分減ってから別プランで考える                                                               |
| Task に `umbrella_only` を付けない（サブモジュールのコミットでも退役 ID を止める）                                  | `scoped_staged_files()` がコミット元のステージを読むので、そのまま動く。退役 ID が最も入りやすいのはサブモジュール側 |
| 「新しいモデル・ツールを足すとき」の順序を「置き換え → `retired` に追加」に改める（月次の model-refresh も同じ）    | CI がエラーになると、`retired` を先に足す PR は全サブモジュールの置き換えが済むまで赤くなる                          |

- `retired` の pattern は fnmatch で ID 全体に当たる。`gpt-5*` のように広く書くと `gpt-5.6-sol` など別物まで巻き込む。1 つずつ当てて件数を見る。
- `allow` の `ids` 限定の項目（cursor の memos、`model-selection.md` 自身の例など）は、新しく退役にした ID が `ids` に無いとエラーになる。`retired` を足すたびに `allow` の `ids` を見直す。
- `precommit/__main__.py` は precommit-followups も触る。着手時に同プランの進み具合を確かめ、競合するなら同プランの後に回す。
- 他のエージェントが並行して古い ID を足している可能性がある。`--warn-only` を外す直前にもう一度全走査する。

## ルール更新ポイント

- `maintenance/docs/lefthook-automation.md`: pre-commit のジョブ一覧に「モデル参照（退役 ID）」を足す。
- `maintenance/docs/model-selection.md`: 「実行の場所」の CI と pre-commit の記述を、エラーにする運用に書き換える。「新しいモデル・ツールを足すとき」の順序も改める。
- `maintenance/scripts/AGENTS.md`: `check_model_refs.py` の説明（CI・pre-commit での扱い）。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 依存確認（Step3〜6 が `implementing-done`）→「`retired` 追加」「pre-commit の Task とドキュメント」「CI の `--warn-only` 削除」の 3 TODO、各 1 コミット。

## 実行中に判明した変更

- Step1 の仕分け（[progress/01-research-results.md](progress/01-research-results.md)）を受けて「触るファイル」の置き換え先・対象を確定した。
- 実行時には未登録 ID も 0 件だったので、候補一覧に加えて `gpt-4*`（`gpt-4.1`・`gpt-4-turbo` を含む）と `claude-opus-4*` も退役にした。残る出現はすべて `allow` の記録・テスト。詳細は [progress/08-enforce-results.md](progress/08-enforce-results.md)。
- `Task.call="list"` に `args` を渡す形にした（新しい `call` 値は足さない）。
