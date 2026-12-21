---
type: Plan Step
status: implementing-done
---

# Step 6: 文書とエージェント向けの使い方

## やること

- `tools/skill-tools/docs/upstream.md` を新規に書き、README のコマンド表（`skills`・`hooks` の `upstream`、`tools` の `reinstall`）と「ドキュメント」の一覧に足す。`docs/hooks.md` に `hooks upstream` への導線を 1 段落足す。`docs/cli-reference.md` は Step 1〜5 の挙動を変えるコミットで既に再生成されているはずなので、差分が無いことを確かめる。
- `skill-tools-cli` スキルに、他リポジトリでスキル・フック・ツールの不具合に気づいたときの判断順を書き、既存の「FB を残すところまで」「SKILL.md の編集は対象外」の記述と食い違わないようにする。
- 版と CHANGELOG は Step 1〜5 の挙動を変えるコミットで上げ済み。このステップは docs とスキルだけなので CHANGELOG には書かない（`tools/skill-tools/AGENTS.md` の規約）。

## 読むべきファイル・実行推奨Grep

**文書の規約を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/AGENTS.md` — docs と README の書き分け、`cli-reference.md` の再生成のされ方
- 読む: `tools/skill-tools/docs/link-mode-and-store.md` — 1 機能 1 ページの書き方の手本（「〜する前に知っておくこと」の節）
- 読む: `tools/skill-tools/tests/test_docs_links.py`・`tools/skill-tools/tests/test_help_doc.py` — 文書に掛かっている検査

**スキル側の書き方を確認するため（優先度: 高）**

- 読む: `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` の全体。特に description（「SKILL.md の編集自体は対象外」）、`feedback` 節（「その場でするのは FB を残すところまで。自動改稿しない」）、「終了コードの読み分け」の表、「やらないこと」の節、既存の `tools/skill-tools/docs/...` 参照の書き方
- 読む: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md` — スキル変更時の手順（`meta.version` の上げ方、description を変える場合の扱い）

## 触るファイル

- 新規: `tools/skill-tools/docs/upstream.md` — スキルの判定表、`--force`・`--include-new`・`--include-deleted`・`--patch`、フックの書き戻し（対応表・再ビルドでの確認・登録エントリと seed を戻さない理由）、ツールは直接編集と `tools reinstall`、書き戻し後にやること（版上げ・source 側のコミット・`feedback resolve`）、リンク方式での影響範囲、他のプロジェクトは次の `skills update` で取り込むこと（そちらにも編集があれば drift で止まる）
- 変更: `tools/skill-tools/README.md` — コマンド表の `skills`・`hooks` 行に `upstream`、`tools` 行に `reinstall`、ドキュメント一覧に `docs/upstream.md`
- 変更: `tools/skill-tools/docs/hooks.md` — `hooks upstream` の要約と `docs/upstream.md` へのリンク
- 変更: `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` — `## \`upstream\``節を`feedback` 節の前に追加。description の「SKILL.md の編集自体は対象外」を「スキルの新規作成は対象外。配置先で直したスキルを source へ書き戻す手順は含む」の趣旨に改め、`feedback` 節の「FB を残すところまで」に「書き戻しを頼まれた・了承を得た場合を除く」を足す。終了コードの表と「やらないこと」を見直す。`meta.version` を上げる

## 決定事項

| 決定                                                                                                                                                                                                                                                                                                                                     | 理由                                                                                                         |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| スキルには「書き戻しは別のリポジトリを書き換えるので、ユーザーの了承を取ってから実行する」と書く                                                                                                                                                                                                                                         | 他リポジトリで作業中のエージェントが、ユーザーの知らないうちに AI リポジトリの作業ツリーを変えないようにする |
| 判断順（スキル・フック）: ①`config show` で source が local か確かめる → ②配置先のコピーを直して動作を確かめる → ③`skills upstream --dry-run`／`hooks upstream --dry-run` → ④了承を得て実行 → ⑤source 側での版上げ・コミットは、その場で頼まれていなければ案内だけ。local でない・衝突したときは `--patch` の差分を付けて `feedback add` | FB の往復を省けるときは省き、省けないときも差分付きで FB の質を上げる                                        |
| 判断順（ツール）: `tools list --json` で場所と `editable` を見る → 了承を得て source のツールを直接直す → source 側でそのツールのテストを回す → `editable: false` なら `tools reinstall <name>`                                                                                                                                          | ツールは他リポジトリにコピーが無い。editable は直した時点で全プロジェクトに効くので、テストを先に回す        |
| 新しい節の docs 参照は、既存の SKILL.md の書き方（`tools/skill-tools/docs/...` を参照先として挙げる形）に合わせる。AI リポジトリのサブモジュール名など、配布先で意味を持たない手順は書かない                                                                                                                                             | 既存本文と書き方を揃える。リポジトリ固有の案内は CLI の出力に任せる                                          |

## ルール更新ポイント

- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`（既存に節を追加・既存の記述を改める）: 上の判断順と了承の要件
- `maintenance/docs/` は変更不要の見込み。AI リポジトリ側の運用（書き戻された変更を誰がコミットするか）を決める必要が出たら、`maintenance/docs/repo-layout.md` の「サブモジュール」節に追記する

## 進め方

- **実行主体**: メインエージェント。docs の記述と `--help` の照合だけサブエージェントに任せてもよい（差分の採否はメインが決める）。
- **TODO化**: 「skill-tools の docs・README」「skill-tools-cli スキル」の 2 項目。後者は `tools/` の中の別コミットにする。

## 実行中に判明した変更

- `tools/skill-tools/AGENTS.md` の docs 一覧にも `docs/upstream.md` を足し、スキルの link 方式の「編集しない」の記述を `upstream` と書き分けた（[progress](progress/06-implementation-notes.md)）
