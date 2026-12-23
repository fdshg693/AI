---
type: Plan Step
status: implementing-done
---

# Step 3: 記入例と `threads` を合わせ、2.0.0 としてコミットする

## やること

記入例を新しい書式に直し、`plans` を取り込んでいる `threads` の記述と記入例を合わせ、版と CHANGELOG を仕上げて templates をコミットする。

## 読むべきファイル

**記入例の役割を保つため（優先度: 高）**

- 読む: `templates/core/plans/references/` の全ファイル
- 読む: `templates/core/threads/references/planning/` の全ファイル

**版の上げ方を確かめるため（優先度: 高）**

- 読む: `templates/core/VERSIONING.md`

**参照の消し漏れを防ぐため（優先度: 中）**

- Grep: `snapshot|実装ステータス|99-completion|スナップショット` を `templates` で

## 触るファイル

すべて `templates/core/` の中。

### 新規

- `plans/references/postal-code-autofill/99-wrap-up.md`
- `threads/references/planning/article-publish-state/99-wrap-up.md`

### 変更

- `plans/references/postal-code-autofill/` — 概要の `steps:` と「組み替えの記録」、ステップの「作業単位」、progress からの完了記録の移動
- `plans/references/tag-popularity-sort.md` — `steps:`、報告事項
- `plans/README.md`・`plans/template.toml`（`version` と `description`）・`plans/CHANGELOG.md`
- `threads/AGENTS.md` — `snapshot_plan.py` を使った読み替えの例を `lint_plans.py` に変える
- `threads/guides/thread-updating.md` — `snapshot/` への言及を消し、完了したプランは報告まで済ませて削除だけを待つと書く
- `threads/guides/thread-closing.md` — 完了記録の場所と、`depends_on`／`blocks` でつながるプランの扱いを合わせる。クローズ時の削除も、ユーザーに確認してから行う
- `threads/references/planning/`（`article-publish-state/` と `publish-at-utc.md`）・`threads/template.toml`・`threads/CHANGELOG.md`
- `tests/test_lint_plans.py` — 記入例がエラー 0 で通るテストを足す
- `repo-plans/guides/03-foundation.md` — plans との対応表の、progress と完了記録の行。`repo-plans` の `template.toml`・`CHANGELOG.md`（1.0.1）
- `README.md` — plans の説明の「初版のスナップショット」と、ruff の除外の例の `snapshot_plan.py`

### 削除

- `threads/references/planning/article-publish-state/progress/99-completion.md`

## 決定事項・注意点

- **コミットと版**: Step 1〜3 はステップごとにコミットし、`plans` を 2.0.0 → 2.0.1 → 2.0.2 と上げる。pre-commit が HEAD と比べて版の上げ忘れを止めるため。1 コミットにまとめると、長い間コミットできず、途中で止められない。Step 3 が終わるまで push しない。それまでの版はガイドと lint が食い違っている。
- `postal-code-autofill` は完了状態の見本のまま、組み替えの例を兼ねさせる。Step 2 からフォームの組み込みを分けた形にするとファイルが 1 つ増えるので、増やさずに「組み替えの記録」の 1 行だけで示せないかを先に試す。
- `paused` の見本は記入例に置かない。書き方はガイドの例で足りる。
- 記入例の hash は架空のもの。lint は形だけを見る。
- `threads` は minor を上げて 1.1.0 にする。手元の作業が要る変更は、子の `plans` 側の 2.0.0 で伝わる。CHANGELOG に「`plans` 2.0.0 と一緒に、`--major` を付けて更新する」と書く。付けないと、新しい `threads` のガイドと古い `plans` が混ざる。
- `publish-at-utc.md` は `done` のステップが無いので、`implementing-started` に変える。
- `plans` の CHANGELOG の「導入先の作業」には、次を順に書く。
  1. 各プランの概要に `steps:` を足し、ステップファイルの `status` を消す（`implementing-done` → `done`、`implementing-started`・`implementing-in-progress` → `in-progress` か `paused`、それ以外 → `todo`）。概要の `status` を `steps` に合わせる
  2. 概要の `## 実装ステータス` を消す
  3. 未完了のプランに `99-wrap-up.md` を足し、progress に埋もれた気づきを `報告事項` に移す。単一ファイル完結プランには、`steps` の `wrap-up` と、`報告事項`・`完了記録` の節を足す
  4. `done` でないステップに `## 作業単位` を足す。`paused` にしたステップには `## 中断メモ` も足す
  5. `snapshot/` がコミット済みなのを確かめて消す
  6. 完了済みのプランは、報告してから削除する
  7. 整形ツールの除外から `snapshot_plan.py`・`snapshot/` を外す
- `lint_threads.py` の除外リストにある `snapshot` は残す。移行前のフォルダがあっても困らない。

## ルール更新ポイント

- `templates/core/plans/CHANGELOG.md`・`templates/core/threads/CHANGELOG.md`

## 進め方

- **実行主体**: メイン。
- **TODO化**: 「plans の記入例」「threads と repo-plans」「README・版・CHANGELOG」「検査とコミット」の 4 つ。
- **検証**: テンプレート集のルートで次を実行し、どれもエラー 0 にする。互いに独立なので並べて実行してよい。
  - `uv run core/plans/lint_plans.py --examples core/plans/references`
  - `uv run core/plans/lint_plans.py --examples core/threads/references/planning`
  - `uv run core/threads/lint_threads.py --examples core/threads/references`
  - `uv run core/check_readmes.py`
  - `uv run core/check_template_versions.py`
  - `uv run python -m unittest discover -s core/tests`
- コミットは [committing](../../maintenance/plugin/skills/committing/SKILL.md) の「サブモジュールの中を変えたとき」に従う。
