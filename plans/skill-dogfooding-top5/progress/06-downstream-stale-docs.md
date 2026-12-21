# Step 6: 対象外の古い記述の修正メモ

## 実施内容

- 公式ページの取り直しは省いた。Step 1 の取得（2026-12-22）と同じ日に着手したため。正本は修正済みの antigravity-memory 1.1.1。
- Grep（`12,000|未文書|250文字|IDE で作った|IDEでの生成|~/.gemini/GEMINI.md`）で、一覧に無い `agent-compat/docs/differences/index.md` の比較表（Antigravity 列の「ルール」「メモリファイル」）にも同じ古い記述を見つけ、対象に加えた。
  - ルール: 「glob のキー名は未確定」→「`trigger` 4 種が必須、glob は `globs:`」
  - メモリファイル: 「ルートの `GEMINI.md`・`AGENTS.md`、`~/.gemini/GEMINI.md`」→「ワークスペース〜ルート。下位は読まない」
- `agent-compat/docs/differences/antigravity.md` の「ルール」「メモリファイル」節を antigravity-memory の言い回しに寄せて書き直した（一覧の全項目）。
- `.agents/README.md` の根拠を公式 `docs/rules` に差し替え、`glob:` が公式の受け付ける単数形であることを書いた。`agents-rules` CLI は変えていない。
- `agent-compat/formats/antigravity/rule/src.example.md` は `glob:` のままで正しいので変えていない。

## 完了記録

- 完了範囲: Step 1〜6 すべて。Step 1〜5 は 5 スキルとも `needs-fix` → 改善 → `fixed`（`maintenance/skill-risk/dogfood.yaml`）。Step 6 で Step 1 由来の対象外の古い記述 2 ファイル + Grep で見つけた 1 ファイルを直した。Step 2〜5 からの追記は無かった。
- 検証: `uv run plans/lint_plans.py plans`、`pnpm exec prettier --check`（変更した Markdown）。
- 計画との差分: Step 6 の対象に `agent-compat/docs/differences/index.md` を足した（Grep で見つけたもの）。ほかは差分なし。
- 持ち越し（このプランでは直さない。`skill-dogfooding` 自体を対象にした別の周回で扱う）:
  - skill-dogfooding 本文の `--add-dir C:/C/ai` が Windows のパス
  - `run_dogfood.py` の拒否リストが入れ子の `claude`（`--dangerously-skip-permissions` など）を止めない。`--max-budget-usd` は内側の `claude -p` に効かない
  - `disable-model-invocation: true` のスキルをスラッシュコマンドで起動すると `run_dogfood.py` が `NOT INVOKED` と出す
