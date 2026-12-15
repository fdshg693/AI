---
type: Plan Step
status: implementing-done
---

# Step 1: skill-tools の CHANGELOG

> [00-overview.md](00-overview.md) の続き。

## やること

- `tools/skill-tools/CHANGELOG.md` を新設する。見出しは `## <版> - <YYYY-MM-DD>`、その下を `Added` / `Changed` / `Fixed` に分ける（Keep a Changelog の形）。
- 過去分は 0.15.0 までの skill-tools 改善シリーズ（`660dd9b`〜`657e516`）だけを、コミットから要約して載せる。それより前は「`git log -- skill-tools` を参照」と 1 行書く。
- 見出しの形・版の降順・先頭の版が `pyproject.toml` の版を超えないことをテストで確かめる。
- README から CHANGELOG へリンクし、`self-update` の説明にも「何が変わったかは CHANGELOG」と添える。

## 読むべきファイル

**版の上がり方を確認するため（優先度: 高）**

- 読む: `maintenance/scripts/release/bump_tool_versions.py` — 手で上げた版を尊重する条件（`should_bump`）
- 実行: `git -C tools log --reverse --format='%h %as %s' 660dd9b^..657e516 -- skill-tools` と、各コミットの `skill-tools/pyproject.toml` の版

**書き足す場所を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/README.md`・`AGENTS.md`
- Grep: `バンプ|bump` in `maintenance/docs/tool-conventions.md`

## 触るファイル

### 新規

- `tools/skill-tools/CHANGELOG.md`
- `tools/skill-tools/tests/test_changelog.py`

### 変更

- `tools/skill-tools/README.md` — リンク
- `tools/skill-tools/AGENTS.md` — 「挙動を変えたら CHANGELOG に書く」
- `maintenance/docs/tool-conventions.md` — 変更履歴を持つツールの版上げ

## 決定事項・注意点／落とし穴

- `Unreleased` の見出しは使わない。Step2 の `--fixed-in` に書く版が、変更と同じコミットで決まっている必要がある。
- docs・テストだけのコミットでもパッチは自動で上がる。CHANGELOG に無い版があるのは正常なので、テストで「全ての版が載っている」ことは求めない。CHANGELOG の冒頭にも書く。
- 書き手は利用者向けに書く。内部のリファクタリングは載せない。

## ルール更新ポイント

- `tools/skill-tools/AGENTS.md`（このステップ）: 挙動を変えるコミットでは `pyproject.toml` の版を手で上げ、同じ版の見出しを CHANGELOG に足す
- `maintenance/docs/tool-conventions.md`（このステップ）: 「プランでは版数を固定せず『フック任せ』と書く」の項に、変更履歴を持つツールの例外（コミットごとに手で上げる。プランに番号は書かない）を足す。CHANGELOG は任意で、今あるのは skill-tools だけ

## 進め方

- **実行主体**: メイン。
- **TODO化**: 全体で 1 TODO。
