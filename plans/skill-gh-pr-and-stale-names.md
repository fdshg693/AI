---
type: Plan
status: implementing-in-progress
steps:
  stale-skill-names: done
  gh-pr-repositories: done
  wrap-up: paused
---

# スキルの古い案内と gh-pr の対応範囲の修正 実装プラン

部品の依存を整理している間（2026-12-24）に見つかった、以前からある問題を直す。2 つのステップは独立している。

## やること

- **stale-skill-names**: 今は無いスキル名の案内を直す。
  - `claude-code-memory` の `configuring-settings` → `claude-settings`
  - `review` の `pr-check` → `gh-pr`
- **gh-pr-repositories**: `gh-pr` スキルを次の場合にも使えるようにする。
  - GitHub の remote が無いリポジトリ: 読み込み時の `gh repo view` が失敗し、スキル自体が読み込めない（試して確認）。
  - fork からの PR: `pr-create.py` が `gh pr create --head <branch>` を呼び、fork で要る `<user>:<branch>` の形にしない（コードを読んで判断。実際の fork では試していない）。

`gh-pr-repositories` の直し方:

- 読み込み時の 3 コマンドを、新しい `pr-status.py` 1 つに置き換える。ブランチ・リポジトリ・open な PR を出し、git リポジトリでない・remote が無い・`gh` が失敗するときも、理由を本文に出して終了コード 0 で終わる。
- `pr-create.py` は PR の宛先を推測しない。宛先は `GH_REPO`、次に `gh repo set-default` の設定で決める。
  - 宛先が `origin` と違えば、`--head <origin の owner>:<branch>` と `-R <宛先>` を渡す。base との差分は、宛先を指す remote を fetch して比べる。その remote が無い・fetch できないときは中断する。
  - `origin` が fork で宛先が未設定なら、push の前に中断し、設定方法を出す。
  - `origin` が organization の fork なら、push の前に中断する。
  - `origin` を `gh` で調べられないとき（SSH のホスト別名の一部、GitHub Enterprise など）は、今までの動作のままにする。
- open な PR の検索は、他人の fork の同名ブランチを拾わないよう `gh api repos/<宛先>/pulls?head=<owner>:<branch>` で絞る。
- `pr-detail.py` のコメント取得先も同じ宛先に揃える（`pr_common.py` 側で直す）。

## 読むべきファイル・実行推奨Grep

**古い名前の消し漏れを防ぐため（優先度: 高）**

- Grep: `configuring-settings|pr-check`（`skills/`。2026-12-26 の時点で上の 2 か所だけ）

**gh-pr の直し方を決めるため（優先度: 高）**

- 読む: `skills/plugins/coding/skills/gh-pr/SKILL.md` — 読み込み時に実行するコマンド
- 読む: `skills/plugins/coding/skills/gh-pr/pr-create.py`・`pr_common.py` — head の渡し方と、`-R` の扱い

## 触るファイル

- 変更: `skills/plugins/cc-knowledge/skills/claude-code-memory/SKILL.md`・`skills/plugins/coding/skills/review/SKILL.md`
- 変更: `skills/plugins/coding/skills/gh-pr/` の `SKILL.md`・`pr-create.py`・`pr_common.py`・`README.md`
- 新規: `skills/plugins/coding/skills/gh-pr/pr-status.py`

## 決定事項・注意点

- `SKILL.md` を変えたら `meta.version` も上げる。
- 決定（2026-12-26）: `gh-pr` を fork に対応させる。宛先と push 先の違いは `gh` と `git remote` だけで分かり、変更が小さい。
- 名前の比較は、改名・大文字小文字の違いで誤判定しないよう、API が返す正規名で行う。
- 対象外: GitHub Enterprise の fork、`origin` が本家で別の remote が自分の fork の構成。
- 読み込み時に `python` が要る。無い環境でも読み込めるよう `|| echo` を付ける。
- organization が持つ fork は対象外と `SKILL.md` に書く。`gh pr create --head` が organization の `<user>` に対応していない（`gh pr create --help`、cli/cli#10093）。
- 実際の fork から PR は作らない（外部に公開されるため）。`gh`・`git push` を偽物に差し替えて、渡す引数で確かめる。
- `oss-notes` テンプレートは、この 2 点を理由に `gh-pr` を同梱していない。直っても、メモ用リポジトリで開くと対象の OSS を見ない問題は残るので、同梱は自動では戻さない。

## ルール更新ポイント

- なし。

## 進め方

- **実行主体**: メイン。
- 検証: 上の Grep が 0 件になる。remote の無いリポジトリで `gh-pr` の読み込み時コマンドが終了コード 0 で終わる。fork の構成で `pr-create.py` が正しい `--head`・`-R` を渡し、fork でない構成の動きは変わらない。

## 報告事項

- 実際の fork から PR を作る所は試していない。偽の `gh` で渡す引数を、実際の `gh` で読み取りだけを確かめた。
- 読み込み時の PR 一覧から、レビュー状態の表示が無くなった（`gh api` の PR 一覧に含まれないため）。`pr-detail.py <N> view` で見られる。

## 完了記録

- 2026-12-26: 2 ステップを `skills` の `1ef5e09` で完了。残りは、アンブレラでのポインタ更新と、このプランの削除の了承。
