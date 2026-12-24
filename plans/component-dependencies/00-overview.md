---
type: Plan
status: implementing-in-progress
steps:
  01-remove-workflows: done
  02-declare-needs: done
  03-protect-and-status: done
  04-install-with-needs: done
  05-template-bundles: done
  06-first-bundles: paused
  07-publish: todo
  99-wrap-up: todo
---

# 部品どうしの依存の明示と一括導入 実装プラン - 概要

スキル・フック・ツール・テンプレートをまとめて「部品」と呼ぶ。

## 要件

- テンプレートが、一緒に使うスキル・フック・ツールを宣言でき、`skill-tools templates install <name>` でスキルとフックまで入る。
- スキルだけを入れたとき、動作に欠かせないスキルとフックも入る。フックやツールだけを入れたときは、それを使うスキルが画面に出る。
- 後から一部が欠けたとき（削除、別の端末での clone など）は、`skill-tools status` で分かり、同じ `install` の再実行で直る。
- テンプレートの本文は、これまでどおりスキルもフックも無いエージェントで使える。
- `repo-workflows.yaml` と `skill-tools workflows` を廃止する。

### 現状の問題（2026-12-24 に計測）

- `SKILL.md` の `meta.requires_*` のうち、導入時に使われるのは `requires_repo_tools` と `requires_env`（不足の警告）だけ。`task-tracker` スキルだけを入れても、前提のフック `task_tracker_session` が無いことを知らされない。
- `requires_skills` には「無いと動かない」と「関連する」が混ざっている。持っているのは 73 スキルで、再帰的にたどると `agent-logs-cli` は 22 個、`upstream-docs-sync` は 17 個につながり、5 スキルは循環する。そのまま自動導入には使えない。
- テンプレートが宣言できるのは、他のテンプレートを含む `[[includes]]` だけ。

### 対象外

- 依存の版の指定。部品の組み合わせは source の 1 つのコミットで決まる
- 依存として入れた部品の自動削除。自分で入れたものと区別する記録を持たないため
- ツール（CLI）の自動インストール。任意のコマンドを端末全体に対して実行することになるので、コマンドの案内だけにする
- サブエージェント（`agents/*.md`）の配布。skill-tools が扱っていないので、サブエージェントが無いと動かないスキル（`proposing-flow` など）は一式に入れない
- Claude Code のプラグインとして入っているスキルの検出（`needs.skip` で対処する）

## 実装ステップ

1. [01-remove-workflows.md](01-remove-workflows.md) — 廃止と、公開前に入れておく互換性の修正
2. [02-declare-needs.md](02-declare-needs.md) — スキルの必須を書く項目と検査を作り、値を入れる
3. [03-protect-and-status.md](03-protect-and-status.md) — `sync` が必要な部品を消さないようにし、`status` で不足を示す
4. [04-install-with-needs.md](04-install-with-needs.md) — `skills install` が必須の部品も入れる
5. [05-template-bundles.md](05-template-bundles.md) — テンプレートが同梱する部品を宣言し、一緒に入れる
6. [06-first-bundles.md](06-first-bundles.md) — 実際のテンプレートに宣言を書いて試す
7. [07-publish.md](07-publish.md) — 公開

番号順に進める。3 を 4 より先にするのは、自動で入れたスキルを次の `skills sync` が消すのを防ぐため。

## 主要な決定事項

| 決定                                                                                                                    | 理由                                                                                                                                                          |
| ----------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 組み合わせの中央一覧は作らず、依存は**部品自身**に書く。まとまりとして見せたいものはテンプレートにする                  | `repo-workflows.yaml` は部品から離れた場所にあり、導入時に何も起きないので使われなかった                                                                      |
| スキルの必須は、新しい項目 `needs_skills`・`needs_hooks` に書く。**`requires_*` の値と意味は変えない**                  | `requires_skills` を必須の意味に変えると、73 スキルの振り分けが要る。導入済みの古い `SKILL.md` や古い source の値も必須と読み違え、無関係なスキルが大量に入る |
| 依存は**使う側だけ**が書き、逆向きは計算で求める                                                                        | 同じ事実を 2 か所に書かない。フックの `catalog.json` は公開済みの skill-tools がキーを厳格に検査するので、項目を足すと古い版の `hooks` が全部止まる           |
| 必須の部品もテンプレートの同梱も、**既定で一緒に入れ**、理由（`needed by X`）を表示する。`--no-deps` で外せる           | 警告だけでは見落とし、一部だけが入る                                                                                                                          |
| テンプレートの同梱は、無くても本文の手順が回るものとして書く                                                            | どのエージェントでも使える利点を残す                                                                                                                          |
| 誰の依存で入ったかを manifest や lock に記録しない。入っている `SKILL.md` と source の `template.toml` から毎回計算する | どちらの形式もキーを厳格に検査するので、項目を足すと古い版が止まる                                                                                            |
| 入れなくてよい部品は、設定の `needs.skip`（部品名と理由）で外す                                                         | プラグインで入れているスキルなどを、不足と言い続けないようにする。`doctor.skip` と同じ形                                                                      |

### 操作ごとの扱い

| 操作                             | スキルの必須（スキル・フック）             | テンプレートの同梱（スキル・フック） |
| -------------------------------- | ------------------------------------------ | ------------------------------------ |
| `skills install`                 | 入れる                                     | —                                    |
| `templates install`              | 同梱したスキルの必須も入れる               | 入れる                               |
| `hooks install`・`tools install` | — （それを使うスキルを案内する）           | —                                    |
| `skills sync`                    | スキルは入れて残す。フックは不足を知らせる | 残す。足しはしない                   |
| `hooks sync`                     | 残す。足しはしない                         | 残す。足しはしない                   |
| `update`（3 種とも）             | 不足を知らせる                             | 不足を知らせる                       |
| `remove`                         | 必要とするスキルが残っていれば警告して消す | —                                    |
| `status`                         | 不足は要対応（`--exit-code` で `5`）       | 不足を表示するが、要対応に数えない   |

ツールの不足は、今ある導入時の警告と `doctor` に任せる。

## ユーザーへの確認事項と回答

推奨する側で書いてある。変える場合は、該当するステップの着手前に直す。

1. **必須のフックを、スキルやテンプレートの導入で自動登録してよいか**（Step 4）— 推奨: してよい。フックは自動で実行されるコードなので、「`--with-hooks` を付けるまで導入を止める」という案もある。今、必須のフックを持つのは `task-tracker` の 1 件。 → 回答: してよい（2026-12-24）
2. **最初にどのテンプレートへ何を同梱するか**（Step 6）— 推奨: `plans` に `review`、`oss-notes` に `learning-codebase` と `gh-pr`、`spoken-script` に `azspeech-cli`。 → 回答: 個別の回答は無く、Step 6 の実行を頼まれたので推奨で着手（2026-12-24）。試した結果、`gh-pr` は `oss-notes` に合わず外した（Step 6）

## 変更/新規ファイル一覧

（詳細は各ステップ。`tools/`・`templates/`・`skills/`・`site/` などはサブモジュールなので 2 段階コミット）

### 新規

- `tools/skill-tools/skill_tools/needs/`・`tools/skill-tools/docs/needs.md`
- `maintenance/scripts/skill/check/check_needs.py` とテスト

### 変更

- `registry/meta_field.yaml`、`maintenance/scripts/skill/`、`site/skills-site/`
- 必須の部品を持つ `SKILL.md`
- `tools/skill-tools/` の各コマンド・設定・docs
- `templates/core/` の `VERSIONING.md`・`check_template_versions.py`・対象テンプレート

### 削除

- `registry/repo-workflows.yaml`、ルートの `repo-workflows.yaml`、`skill_tools/workflows/`、`cli/workflows_cmd.py` とテスト

## ルール更新ポイント

- `AGENTS.md`・`README.md`・`README_EN.md` と `maintenance/docs/` の関係文書（Step 1）: `repo-workflows.yaml` の記述を消す
- `registry/meta_field.yaml`、`maintenance/docs/skill-meta-fields.md`・`skill-tool-relations.md`（Step 2）: 必須の意味と判断基準
- `tools/skill-tools/docs/needs.md`（Step 3・4、新規）: 操作ごとの扱い、`needs.skip`、終了コード
- `maintenance/docs/skill-tools-contract.md`（Step 1・4・5）: 入力契約
- `templates/core/VERSIONING.md`・`core/AGENTS.md`（Step 5）: 同梱の宣言と、本文での触れ方

## 進め方

- 実行主体は、Step 2 の候補出しだけサブエージェント、ほかはメイン。
- ステップごとに、サブモジュールでコミット → アンブレラでポインタ更新、まで終えてから次へ進む。
- [template-distribution](../template-distribution/00-overview.md) は、`tools` の `windows` ブランチにある未公開の 0.24〜0.26 の公開を待っている。このプランのコミットは同じ履歴に積まれるので、**どのステップの終わりでも公開できる状態を保つ**。着手は妨げないので `depends_on` には書かない。
