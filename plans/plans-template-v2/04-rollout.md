---
type: Plan Step
---

# Step 4: アンブレラの `plans/` を更新し、既存プランを移行する

## やること

1. `skill-tools templates update plans --major` で 2.0.2 を取り込む。
2. 既存プランを新しい書式に移す。
3. pre-commit と CI で lint を動かす。今はどちらでも動いていない。

### 既存プランの移し方（2026-12-23 時点）

着手時に状態を確かめ直す。ほかの端末やエージェントが進めている可能性がある。

| プラン                             | 今の状態                                         | 移し方                                                                                                                                                                                                   |
| ---------------------------------- | ------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `cline-adapter-split.md`           | 未着手                                           | 3 つのチェックボックスを `steps` にし、`wrap-up` を足す                                                                                                                                                  |
| `repo-learning-coach/`             | Step 3 が途中、Step 4 が未着手                   | 書式を移し、`99-wrap-up.md` と、終わっていないステップの作業単位を足す。Step 3 を `in-progress` と `paused` のどちらにするかは progress を読んで決める。Step 4 の作業単位は「Step 3 の後に決める」とする |
| `ai-logs-serverless/`              | Step 5 がほかの端末の返信待ち                    | 同上。Step 5 は `paused` にし、「現在の状況」から中断メモを作る                                                                                                                                          |
| `template-distribution/`           | Step 5 が mac の返信待ち、Step 6 が途中          | 同上。Step 5 は `paused` にする                                                                                                                                                                          |
| `dependency-policy/`               | Step 8 が日付待ち                                | 同上。Step 8 は `paused` にする。残りを別のプランに移して終わらせるかは、ユーザーに聞く                                                                                                                  |
| `dependency-refresh/`              | 完了。`dependency-policy` が終わるまで削除を保留 | 要る知見を `dependency-policy` に写し、依存の対を外す。報告して、削除してよいか聞く                                                                                                                      |
| `oss-notes/`                       | 完了。残っている                                 | 「残る制約」を報告し、削除してよいか聞く                                                                                                                                                                 |
| `plans-template-v2/`（このプラン） | 実行中                                           | 書式を移す                                                                                                                                                                                               |

## 読むべきファイル

**更新の動きを確かめるため（優先度: 高）**

- 読む: `tools/skill-tools/docs/templates.md` — `--major`、衝突の解決、lock
- 読む: `templates/core/plans/CHANGELOG.md` の「導入先の作業」

**検査の足し方を合わせるため（優先度: 高）**

- 読む: `maintenance/docs/lefthook-automation.md` — Python の検査は `lefthook.yml` ではなく `precommit` に足す決まり
- 読む: `maintenance/scripts/precommit/__main__.py` の `CHECK_TASKS` と `maintenance/scripts/repo_git.py` の `staged_in_origin`
- 読む: `.github/workflows/umbrella-check.yml` — templates の検査のステップ

**移行するプランの中身（優先度: 中）**

- 読む: 上の表の各プランの概要・未完了のステップ・progress

## 触るファイル

- 変更: `plans/` の配布ファイルと `skill-tools.templates.lock`（`skill-tools` が書く。手で編集しない）
- 変更: 上の表の各プラン
- 削除: `plans/*/snapshot/`
- 変更: `.prettierignore`（`plans/**/snapshot/`）・`pyproject.toml`（`plans/snapshot_plan.py`）
- 新規: `maintenance/scripts/check/` に、ステージされた `plans/` のパス（削除も含む）を集めて `lint_plans.py plans --only ...` を呼ぶ薄いスクリプト。テストを `maintenance/scripts/tests/` に置く
- 変更: `maintenance/scripts/precommit/__main__.py` — `CHECK_TASKS` に `plans/**` で登録する
- 変更: `.github/workflows/umbrella-check.yml` — `lint_plans.py plans` と、上のテスト
- 変更: `maintenance/docs/lefthook-automation.md`
- 変更: `maintenance/plugin/skills/committing/SKILL.md` — 「明示的に依頼されたときだけ」の例外に、`plans/AGENTS.md` に従う作業を足す（push は含めない）。`meta.version` を上げる
- 変更: `plans/AGENTS.md` の「導入先固有の運用」 — コミットは committing スキルの手順で行うこと
- 変更: `plans/dependency-policy/` の `00-overview.md`・`05-policy-and-check.md`・`08-found-issues.md` — `dependency-refresh` へのリンクと、「一緒に削除する」の記述

## 決定事項・注意点

- 移行では書式だけを変え、未完了の作業の中身は変えない。プランごとに 1 コミットにする。
- progress を読み、ユーザーが知っておくべきことと未対応のことを、各プランの `報告事項` に移す。今回の問題の元がここにあるので、省略しない。
- **ファイル名は変えない。** `agent-mailbox` で送った依頼（`ai-logs-serverless`・`template-distribution`）が、プランのパスを指している。
- 移行の前に `main` を取り込み、ほかの端末が同じプランを変えていないかを確かめる。未 push の変更がほかの端末にあれば衝突するので、分からなければユーザーに聞く。
- `snapshot/` は、消す前に `git ls-files` と `git status` でコミット済みと確かめる。ファイルは読み取り専用にしてある。
- プランの削除（`dependency-refresh`・`oss-notes`）は、ユーザーの了承を得てから行う。
- **取り込みのコマンドには `SKILL_TOOLS_TELEMETRY_DISABLE=1` を付ける。** `template-distribution` の収集 API のデプロイ確認が済んでいれば不要。未対応の受け口に送ると、記録が失われる（`plans/template-distribution/06-feedback-and-telemetry.md`）。
- CI での動作は push しないと確かめられない。`tools` は収集 API の確認まで push できないので、確認が残ったら報告事項に書く。
- lint は作業ツリーを読むので、一部だけをステージしたコミットでは内容がずれることがある。`lefthook-automation.md` に書く。
- 別の作業ツリーや端末で `plans/` を使っている人には、取り込んだ時点から新しい lint がかかる。最後の報告でそのことを伝える。

## 計画との差分

- `dependency-refresh` と `oss-notes` も新しい書式に移し、報告してユーザーの了承を得てから削除した。`dependency-policy` は、このまま続けるとユーザーが決めた。
- 検証: 全プランの lint はエラー 0。`steps` を壊したプランのコミットは pre-commit で止まった。`real_hooks.py` は全 29 ケースを 2 つに分けて同時に流し、`commit_all` だけが `.venv` のファイルのロックで失敗した。単独の再実行では 2 回とも成功した。
- `ai-logs-serverless` は「返信待ち」ではなくなっていた。端末の切り替えと状態ファイルの所在の返信が 12-22 までに届いていたので、中断メモに反映した。
- `template-distribution` の Step 6 も、Step 5 の結果を待っているので `paused` にした。
- `maintenance/scripts/AGENTS.md` の `check/` の説明も更新した。

## ルール更新ポイント

- `maintenance/docs/lefthook-automation.md`: 足した検査と、`--only` を使う理由
- `committing/SKILL.md`・`plans/AGENTS.md`: プランに従う作業でのコミットの扱い

## 作業単位

- [x] 更新の取り込みと除外設定
- [x] 未完了プランの移行
- [x] pre-commit と CI
- [x] 完了済みプランの報告と削除

## 進め方

- **実行主体**: メイン。プランごとの progress の読み取りは、サブエージェントに分担させてよい。何を報告事項にするかはメインが決める。
- **検証**: `uv run plans/lint_plans.py plans` がエラー 0。`skill-tools status` に `plans` の衝突・更新待ちが無い。わざと `steps` を壊したプランをステージし、pre-commit が止めることを確かめる。
