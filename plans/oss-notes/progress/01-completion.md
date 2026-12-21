# oss-notes の進捗

## 完了記録

2026-12-11 完了。

## 作ったもの

- `core/oss-notes/`：`AGENTS.md`、`CLAUDE.md`、`README.md`、`guides/`（`recording`・`working`・`reviewing`）、`references/tinycsv/`、`lint_oss_notes.py`。
- `core/README.md`：「場面から選ぶ」、記録系の表、「系統をまたぐ使い分け」に登録。

## 計画との差分

- 正式版の初版をドッグフードと並行して作り、ケース B・D・E は正式版を導入したフォルダで行った。
- 一覧を出す `--review` を lint に足した。
- スターターは作っていない。記入例が1プロジェクト分の積み上がった状態を示しているため。

## 残る制約

- `submitted`・`merged` は実際の PR では試していない。
- 利用者役はどちらも Claude で、他の AI ツールでは試していない。
- コミットはしていない（templates 側とアンブレラ側の2段階が必要）。
