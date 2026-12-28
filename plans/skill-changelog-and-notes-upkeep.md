---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  changelog-rules: done # スキルの CHANGELOG.md を書く基準と、配らないことを文書にする
  changelog-check: done # 形式を pre-commit で検査する
  notes-inventory: done # メモの棚卸しを、定期的に行う手順へ組み込む
  notes-exposure: done # skills-site とプラグインで、メモがどこまで出るかを確かめて決める
  wrap-up: paused
---

# スキルの変更履歴と、リポジトリごとのメモの保守 実装プラン

作成元: `tools/` の `plans/skill-tools-repo-aware/`（Step 2・4・5）。このプランだけで進められるように、要ることは書き写してある。

skill-tools は、スキルのフォルダの次の 2 つを特別に扱うようになった。どちらもアンブレラの側に、書く基準・検査・手入れの手順が無い。

- `CHANGELOG.md`（0.39.0 から）— 導入先に配らず、`skills update` が元から読んで、間の版の内容を表示する。
- `repo-notes/<repo_id>/`（0.44.0 から。試験的）— そのスキルを使うリポジトリごとのメモ。導入先には、自分のリポジトリの分だけを配る。

## やること

- **changelog-rules**: `skill-tools-contract.md` に、スキルの `CHANGELOG.md` の扱いと書く基準を足す。
- **changelog-check**: ステージしたスキルの `CHANGELOG.md` と `SKILL.md` から、形式の誤りを検査する。
- **notes-inventory**: メモの棚卸しを、既にある周回の中で行えるようにする。
- **notes-exposure**: メモが skills-site と、プラグインとしての導入でどう見えるかを確かめ、載せるかを決める。

## 読むべきファイル・実行推奨Grep

**書く基準と形式を確かめるため（優先度: 高）**

- 読む: `maintenance/docs/skill-tools-contract.md` — 節の書き方。「9. スキルの `repo-notes/`」の節がある
- 読む: `tools/skill-tools/skill_tools/install/changes.py`・`templates/changelog.py`・`templates/catalog.py` の `parse_version` — 読む側が受け付ける形
- 読む: `tools/_plugin/my-tools/skills/skill-tools-cli/CHANGELOG.md` — 今ある唯一の実例
- 読む: `templates/core/VERSIONING.md` の「CHANGELOG の書き方」 — そろえる相手

**検査のつなぎ方を確かめるため（優先度: 高）**

- 読む: `maintenance/scripts/precommit/__main__.py` の `CHECK_TASKS`、`maintenance/scripts/skill/check/check_skill_version_bump.py`、`maintenance/scripts/skill/AGENTS.md`
- 読む: `maintenance/scripts/tests/test_precommit_main.py`

**棚卸しと公開の範囲を決めるため（優先度: 中）**

- 読む: `tools/skill-tools/docs/repo-notes.md` の「棚卸し」 — 判断の基準の正本
- 読む: `maintenance/plugin/skills/skill-dogfooding/SKILL.md`・`maintenance/docs/skill-risk-maintenance.md`
- 読む: `site/skills-site/scripts/publication-core.mjs` の `discoverSkills` — スキルのフォルダの全ファイルを一覧と ZIP に入れている。`SKILL.md` を探す所も `repo-notes/` を除いていない

## 触るファイル

### 新規

- `maintenance/scripts/skill/check/check_skill_changelog.py`・`maintenance/scripts/tests/test_check_skill_changelog.py`

### 変更

- `maintenance/docs/skill-tools-contract.md`・`maintenance/docs/skill-md-commits.md`・`maintenance/docs/lefthook-automation.md` — 扱い、検査、直し方
- `maintenance/scripts/precommit/__main__.py`・`maintenance/scripts/tests/test_precommit_main.py`・`maintenance/scripts/justfile`・`.github/workflows/umbrella-check.yml`
- `maintenance/plugin/skills/committing/scripts/commit.py` — 検査で止まったときに出す直し方
- `maintenance/scripts/AGENTS.md`・`maintenance/scripts/skill/AGENTS.md` — スクリプトの一覧
- `maintenance/scripts/skill/query/rank_skill_risk.py`・`maintenance/scripts/tests/test_rank_skill_risk.py`
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md`・`maintenance/docs/skill-risk-maintenance.md`
- `site/plans/hide-repo-notes.md`（新規） — skills-site の変更のプラン（`notes-exposure`）

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                  | 理由                                                                                                                                                                 |
| ------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `CHANGELOG.md` は任意。使う側の対応や判断が変わる変更があるスキルだけに置く                                                           | 百を超えるスキルに空の履歴を増やさない。無いスキルでも、`skills update` は変わったファイルを、`skills diff` は本文の差分を出す                                       |
| 誤字や言い回しの修正は載せない。載っていない版があるのは正常とする                                                                    | 読む側が、対応の要る変更を見つけやすくするため。検査も「最新の見出し = `meta.version`」とは求めない                                                                  |
| 検査するのは、見出しが `## X.Y.Z - YYYY-MM-DD`、日付が実在する、版が新しい順で重複が無い、最新の見出しが `meta.version` 以下、の 4 つ | 外れると、`skills update` がその版を黙って飛ばすか、まだ無い版を予告する。`CHANGELOG.md` のあるスキルの `meta.version` は `X.Y.Z` に限る（比べられないと出ないため） |
| 新しい版の見出しが無いことは、エラーにしない                                                                                          | 載せない版があるのが正常なので、書き忘れとは区別できない。基準の文書で促す                                                                                           |
| 棚卸しは新しい定期実行を作らず、`skill-dogfooding` の周回に入れる                                                                     | 周回は 1 回に 1 スキルを選んで読む。そのスキルにメモがあるときだけ、一緒に見ればよい。メモが増えて足りなくなったら見直す                                             |
| skills-site にはメモを載せない方向で決める                                                                                            | ZIP を取った人にほかのリポジトリの事情は要らない。配る側の決まり（自分の分だけ）ともそろう                                                                           |

- 契約の `repo-notes/` の節に、読むコマンド（`skill-tools notes`、0.46.0 から）と、基準の正本 `tools/skill-tools/docs/repo-notes.md` へのリンクを足す。
- 検査は、`CHANGELOG.md` だけを変えたコミットと、`SKILL.md` の版だけを変えたコミットの両方で動かす。サブモジュールの中のコミットでも動く形にする（`skill-version-bump-check` と同じ）。
- `### 導入先の作業` の見出しは、テンプレートの CHANGELOG と同じ名前にそろえる。スキルの更新では節がすべて表示されるので、機械が探しているわけではない。
- 検査の対象は、同じフォルダに `SKILL.md` がある `CHANGELOG.md` だけ。`templates/core/*` やツールの `CHANGELOG.md` に当てない。
- `CHANGELOG.md` と `SKILL.md` は、どちらも index から読む。作業ツリーから読むと、ステージし忘れた版上げで検査が通る。
- 契約の「8. バンドルコピーの除外/包含ポリシー」の既定除外に、`CHANGELOG.md` が抜けている。新しい節と一緒に直す。
- CI（`.github/workflows/umbrella-check.yml`）は `precommit check` を呼ばず、検査とテストを 1 つずつ並べている。新しい検査とテストもそこに足す。
- 棚卸しは、周回の「1. 選ぶ」の後に置く。判定が `ok` でも行い、メモだけの変更では `meta.version` を上げない。
- `rank_skill_risk.py` は、スキルのフォルダの変更をすべて「最後の変更」に数える。メモを足しただけで順位が下がらないように、`repo-notes/` の変更を除く。
- `notes-exposure` の結果（2026-12-28）: プラグインとして入れると、全リポジトリのメモが入る（隔離した設定で、相対パスと `git-subdir` の両方を確認）。契約の 9 節に書いた。外す仕組みは作らない（公開済みの内容で、秘密ではないため）。
- skills-site も、今は全リポジトリのメモを一覧と ZIP に入れ、`repo-notes/` の下の `SKILL.md` を独立したスキルとして公開する。メモは載せず、`CHANGELOG.md` は残すと決め、変更は `site/plans/hide-repo-notes.md` に書いた。
- メモを実際に使い始めるのは、`skills/plans/repo-notes-trial.md` の後。`notes-inventory` と `notes-exposure` は、その前に終えておくのが望ましいが、待ち合わせはしない。

## ルール更新ポイント

- `maintenance/docs/skill-tools-contract.md` — スキルの `CHANGELOG.md` の節と、「変更時のチェック」の表の行（`changelog-rules`）
- `maintenance/docs/skill-md-commits.md` — 検査で止まったときの直し方（`changelog-check`）

## 進め方

- **実行主体**: メイン。4 つのステップは互いに独立で、どれも小さいので、1 ファイルのまま進める。
- 検証: `changelog-check` は、4 つの誤りそれぞれと、正しい実例（`skill-tools-cli`）でテストする。変えたスクリプトのテストは `maintenance/scripts/AGENTS.md` の方法で動かす。`notes-inventory` は、一時フォルダの source にメモを置いて `notes list` から判断まで 1 回通す。
- `skill-dogfooding` の `SKILL.md` を変えるときは `meta.version` を上げる。

## 報告事項

- [x] skills-site からメモを外す変更が残っている。`skills/plans/repo-notes-trial.md` でメモを push する前に終えるのが望ましい（`notes-exposure`） → 別のプランへ: `site/plans/hide-repo-notes.md`（要る知見は書き写し済み）
- [x] プラグインとしての導入を確かめたのは Claude Code だけ。Codex・Copilot などのマーケットプレイスでの見え方は確かめていない（`notes-exposure`） → 報告のみ（確かめた範囲は契約の 9 節に書いてある。メモは公開済みの内容で、外す仕組みも作らないので、結果で対応は変わらない）

## 完了記録

- **完了範囲**: 4 つのステップすべて。スキルの `CHANGELOG.md` を書く基準（契約の 10 節）、形式の検査（pre-commit と CI）、`skill-dogfooding` の周回でのメモの棚卸し、メモの見え方の確認と公開範囲の決定。
- **検証結果**: 2026-12-28 に `test_check_skill_changelog.py`・`test_rank_skill_risk.py`・`test_precommit_main.py` の 40 件が通り、リポジトリ全体への `check_skill_changelog` も違反なし。CI での実行は、push 前なので確かめていない。
- **計画との差分**: pre-commit へのつなぎのテストは、`test_precommit_main.py` ではなく `test_check_skill_changelog.py` に置いた。skills-site の変更は、このプランでは行わず別のプランにした。
