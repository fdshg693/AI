---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  links-clean-and-start: done
  tools: done
  skills: done
  workflow: done
  umbrella-merge: done
  submodule-pull-requests: done
  umbrella-pull-request: done
  recut: done
  wrap-up: paused
---

# main を取り込み、PR でマージし、windows を切り直す

## やること

`windows` に最新の `main` を取り込み（アンブレラは 51 コミット先行・297 遅れ）、衝突を解いてテストし、サブモジュール → アンブレラの順に PR を出してマージする。最後に `main` から `windows` を切り直す。

2026-12-28 の `git merge-tree` で見た状態:

| リポジトリ                                                          | 先行 / 遅れ | 衝突                                                           |
| ------------------------------------------------------------------- | ----------- | -------------------------------------------------------------- |
| `site`・`agent-compat`・`infra`・`templates`・`mcps`・`experiments` | 0 / あり    | なし（fast-forward）                                           |
| `tools`                                                             | 4 / 113     | `skill-tools` の 5 ファイル                                    |
| `skills`                                                            | 8 / 34      | `claude-cli-docs`・`gh-pr` と、版だけの 2 スキル、`CATALOG.md` |
| `workflow`                                                          | 23 / 113    | `agentflow` の 6 ファイル                                      |
| アンブレラ                                                          | 51 / 297    | `repo-layout.md`・`uv.lock`・ポインタ 3 つ                     |
| `chat-skills`                                                       | —           | `main` で増えたサブモジュール。取得から行う                    |

### 順序

1. **links-clean-and-start**: `just links-clean` で Junction を外す（サブモジュールの `plans/` は `main` で実体のフォルダに変わった。付けたまま取り込むとアンブレラの `plans/` が上書きされうる）。遅れだけの 6 つを fast-forward し、アンブレラで `git merge --no-commit origin/main` を始める。ルートの `pyproject.toml`・`maintenance/` を先に新しくしないと、`tools`・`workflow` を取り込んだ後の `uv run` とフックが動かない。`chat-skills` は `git submodule update --init chat-skills` で取り、`windows` ブランチを作る。
2. **tools / skills / workflow**: それぞれ `git merge origin/main` し、衝突を解き、テストしてからコミットする。`uv lock` は `tools`・`workflow` の中身がそろってから行う。
3. **umbrella-merge**: ポインタ・`uv.lock`・生成物をそろえてマージをコミットする。`just links-sync` で Junction を戻し、`git -C <sub> check-ignore plans/AGENTS.md` が何も返さないことを見る。
4. **submodule-pull-requests**: 3 つの PR をマージし、各 `windows` を `origin/main` へ fast-forward する。
5. **umbrella-pull-request**: 進んだポインタをコミットしてから PR を出し、`gh pr checks --watch` が通ってからマージする（`--admin` は付けない）。
6. **recut**: 下の「切り直し」。

## 読むべきファイル

- 手順: [branch-and-pr-workflow](../maintenance/docs/branch-and-pr-workflow.md)、[committing](../maintenance/plugin/skills/committing/SKILL.md)
- 移行の手順: `origin/main` の `maintenance/docs/repo-layout.md`「共有していた `plans/` からの移行」と、同じく `branch-and-pr-workflow.md`
- `agentflow` の新しい形: `workflow/agentflow/AGENTS.md` と `cores/claude/AGENTS.md`（`origin/main` の版）。`main` で 0.3.0 になり、ワークフローとコマンドが `agentflow-workflows` に分かれた
- `site-review` が使う `agentflow` の API: `workflow/site-review/site_review/ai.py`・`settings.py`、`tests/review_scripts.py`

## 触るファイル

- `tools/skill-tools/`: 衝突した 5 ファイル
- `skills/plugins/cc-knowledge/skills/`: `claude-cli-docs`・`claude-code-memory`・`claude-logs-investigate`・`CATALOG.md`
- `skills/plugins/coding/skills/`: `gh-pr`・`CATALOG.md`
- `workflow/agentflow/`: 衝突した 6 ファイルと `cores/claude/AGENTS.md`・`test_claude_core.py`
- `workflow/site-review/`: `AGENTS.md`・`config.example.toml` の、`agentflow-workflows` へ移ったコマンドとファイルへの参照
- アンブレラ: `maintenance/docs/repo-layout.md`・`uv.lock`・サブモジュールのポインタ・生成物（`docs/integrations/device-setup.md`・`.claude-plugin/skill-catalog.json` など）

## 決定事項・注意点

- **履歴は merge で取り込む。** rebase・squash は使わない。PR も `gh pr merge --merge`。
- **両側の機能を残す。** 同じ問題を両側で直していたら `main` の実装を採り、`windows` にしか無い修正とテストを足す。
- **`tools`**: `--version` の修正は両側にあるので `main` を採る。`windows` だけにある Windows のロックの修正（`file_lock.py`・`events.py`）は残し、変更履歴は今の版の次に書き直す。`cli-reference.md` は生成し直す。
- **`skills`**: `claude-cli-docs` は、`main` の `uv run` 化と `windows` の PyYAML をやめる変更が同じ問題への別解。起動は `main` の `uv run`、スクリプトは `windows` の標準ライブラリだけの版にする。`windows` の `claude -p` の調査結果は残す。`gh-pr` は `main` の `pr-status.py` を採り、役割が重なる `windows` の `pr-list.py` は消す。版は両側の大きい方より上にする。`CATALOG.md` は手で直さず生成する。
- **`workflow`**: `readable_paths` と `main` の `ask`・`access="full"`・`answer_schema` を両立させる。
  - `full` は Bash を渡すので読み取りを限れない。`readable_paths` と一緒なら、`writable_paths` と同じく `ValueError` にする。
  - コネクタを外す方法は `main` の環境変数を採り、`windows` の `strict_mcp_config=True` は外す（`main` は `full` のときだけ使う）。`max_buffer_size` は残す。
  - 版は 0.3.0 より上にする。
  - `AGENTS.md` は `main` で分割済み。`windows` の追記は対応する先のフォルダへ移す。
- **衝突しなくても壊れうる所**: `site-review` は `agentflow` 0.2 の上で書いた。使っている API は 0.3.0 にも残っているが、テストで確かめる。
- **`uv.lock`**: `main` の版を土台に `uv lock` する。`--upgrade` は使わない。
- **テスト**: 触ったメンバーの全テストを、サブモジュールの PR をマージする前に `just --justfile maintenance/scripts/justfile workspace-test <パス>` で走らせる。失敗したら `origin/main` でも同じように失敗するかを見て、マージが原因かを分ける。独立したものは並列に走らせる。
- **ローカルの設定**: `main` で git 管理から外れたファイルは、マージで実体が消えうる。マージ前に消えるファイルの一覧を見る。
- **切り直し**: `origin/main..windows` が全リポジトリで 0 件と確かめてから、先にローカルの `main` を `git fetch origin main:main` で進め（古い `main` を checkout すると `plans/` の分割前に戻る）、`windows` を消して `origin/main` から作る。merge commit でマージすれば `origin/windows` へは fast-forward で push できるので、リモートのブランチは消さず、`--force` も使わない。
- **止まる条件**: PR の CI がこの変更のせいで落ちて直せないとき、または作業中に `main` が進んで新しい衝突が出たときは、マージせずに見直す。

## ルール更新ポイント

- `agentflow` の `readable_paths` の仕様: `workflow/agentflow/src/agentflow/cores/claude/AGENTS.md`
- それ以外は無し。手順書と違った所があれば `maintenance/docs/branch-and-pr-workflow.md` を直す。

## 進め方

メインのエージェントが通して行う。プランのレビューだけをサブエージェントに 1 回頼む。

## 報告事項

- [x] この端末の `aim-cli` と `agentflow` は editable で入れてあり、取り込むと壊れる。`aim` は Node 版になり、`agentflow` のコマンドは `agentflow-workflows` に移った。入れ直しが要る → 報告のみ
- [x] Windows では、`main` の時点でテストが落ちる: `skill-tools` 6 件、`agentflow` 26 件、`agentflow-workflows` 30 件と収集エラー 8 件（CRLF・パスの区切り・`fcntl` など）。`origin/main` だけのクローンと失敗の一覧が一致し、マージで増えたものは無い → 報告のみ
- [x] `maintenance/scripts` のテストは Windows で 12 分かかる（全件通過。CI の目安は 60 秒） → 報告のみ
- [x] `tools` では `llm/aim2/` が未追跡として出てコミットを止めるので、この端末の `info/exclude` に足した → 報告のみ
- [x] `tools/llm/aim2/` の `.env`・`models.json` は ignore 済みの残骸として残る。`tools/llm/aim/models.json` は Node 版で要る `provider` を持たない → 報告のみ

## 完了記録

- **完了した範囲**: 全リポジトリへの `main` の取り込み、PR のマージ（AI-tools#29、AI-skills#25、AI-workflow#22、AI#43）、`main` からの `windows` の切り直し
- **検証結果**: AI#43 の CI は全件通過（全メンバーのテストを含む）。Windows の手元では、`main` だけのクローンと同じテストだけが失敗した
- **計画との差分**: `claude-cli-use` も両側が同じ版へ上げていたので、版を上げ直した。`main` で消えた `skills/plugins/special` に残った `.pyc` を消した
