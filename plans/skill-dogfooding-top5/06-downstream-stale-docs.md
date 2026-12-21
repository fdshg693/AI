---
type: Plan Step
status: implementing-done
---

# Step 6: 周回中に見つけた対象外の古い記述をまとめて直す

## やること

Step 1〜5 の周回で、対象スキルの外に見つけた古い記述・食い違いを、ここでまとめて直す。周回中は「1 周 = 1 スキル」を守るため直さず、見つけたらこのファイルの「対象一覧」に追記しておく。

対象一覧（周回ごとに追記する。直したら `- [x]`）:

- [x] **Step 1 由来** `agent-compat/docs/differences/antigravity.md`
  - 「ルール」節:
    - 「キー名は公式ドキュメントに無く、IDE で作ったルールから確かめたもの」→ 公式 `docs/rules` に記載がある（`trigger`・`description`・`globs`）。
    - 「glob 対象のキー名は資料で食い違う」→ 公式は `globs`（単数の `glob:` も受け付ける）で、どちらも正しい。
    - 「250文字まで」→ 現行ページに記載なし。
    - 「1ファイル12,000文字まで」→ 24,000 bytes/ファイル + 常時有効なルール全体で 20,000 tokens。
    - `@filename` → 中身を展開しない参照。展開するのは `@[label](path)`。
  - 「メモリファイル」節:
    - 「グローバルは `~/.gemini/GEMINI.md` だけ」→ `~/.gemini/AGENTS.md`・`~/.gemini/config/{AGENTS,GEMINI}.md`・`~/.gemini/config/rules/*.md` も読む。
    - 「サブディレクトリ…未文書」→ 親フォルダはリポジトリのルートまで読み、下位のサブフォルダは読まない。毎ターン前に再読込する。両方あると累積する。
    - 自動メモリの記述に `/learn`（明示実行の提案）を添える。
- [x] **Step 1 由来** `.agents/README.md`
  - 「frontmatterキー名の根拠は … 公式ドキュメント未記載のため、IDEでの生成結果を確認して採用したもの」→ 公式 `docs/rules` に記載がある。根拠をそちらに差し替える。
  - 生成する `glob:` は公式が受け付ける単数形なので、`agents-rules` CLI の変更は不要。

- [x] **Grep で追加** `agent-compat/docs/differences/index.md`
  - 比較表の Antigravity 列: 「ルール」の「glob のキー名は未確定」、「メモリファイル」の「`~/.gemini/GEMINI.md`」（グローバルがそれだけに見える）。

正本は修正済みの [antigravity-memory](../../skills/plugins/ai-tools-knowledge/skills/antigravity-memory/SKILL.md)（1.1.1）と、公式の現行ページ（`https://antigravity.google/docs/<path>.md`）。

## 読むべきファイル・実行推奨Grep

**直す前に（優先度: 高）**

- 読む: 対象一覧の各ファイルの該当節と、正本の対応する節
- 実行: 公式の現行ページを取り直す（`docs/rules`・`docs/customization-discovery`）。Step 1 の取得（2026-12-22）から日が空いていれば差分を確かめる
- Grep: `rg -n "12,000|未文書|250文字" agent-compat/docs agent-compat/formats .agents` — 一覧の漏れを探す

## 触るファイル

### 変更

- `agent-compat/docs/differences/antigravity.md` — サブモジュール `agent-compat`。中でコミットしてからアンブレラでポインタを更新する
- `agent-compat/docs/differences/index.md` — 同上（Grep で追加）
- `.agents/README.md` — アンブレラ

## 決定事項・注意点／落とし穴

| 決定                                                                                                      | 理由                                                                         |
| --------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| 対象は「周回で裏の取れた食い違い」だけ。一覧に無いついでの書き換えはしない                                | 概要の「判定 ok のスキルは直さない」と同じ方針。根拠のない書き換えを混ぜない |
| スキル（`SKILL.md`）が対象に入ったら、そのスキル専用の周回（Step 1〜5 と同じ手順）にせずここで直してよい  | 本流の対象スキルではないので台帳には記録しない。`meta.version` は上げる      |
| コミットはリポジトリごと（サブモジュール → アンブレラのポインタ）。対象が多ければ由来の Step ごとに分ける | 2 段階コミットの規約。どの周回の発見かを追えるようにする                     |
| 全 Step（1〜5）が終わってから着手する                                                                     | 後の周回で同じファイルに追記が入ることがある。まとめて 1 回で直す            |

- `agent-compat/docs/differences/antigravity.md` の「ルール」節は `antigravity-memory` を出典にしているので、正本と同じ言い回しに寄せると次回の食い違いが減る。

## ルール更新ポイント

- なし。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 対象一覧の 1 ファイル = 1 TODO。最後に `uv run plans/lint_plans.py plans`。

## 実行中に判明した変更

- Grep で `agent-compat/docs/differences/index.md` の比較表にも同じ古い記述が見つかり、対象一覧と「触るファイル」に足した。Step 2〜5 からの追記は無かった。詳細は [progress/06-downstream-stale-docs.md](progress/06-downstream-stale-docs.md)。
