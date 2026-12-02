---
type: Plan Step
status: implementing-done
---

# Step 6: 1 回目のドッグフーディングと、findings によるプランの手直し

> [05-dogfood-skill.md](05-dogfood-skill.md) の続き。このステップでは機能を足さない。スキルを手順どおりに使い、足りないものを findings と backlog に残す。

## やること

スキル `wrapper-dogfood` の手順で、`todo_runner` × `haiku` を 2 回回す（課金あり。合計 $1 以内を目安）。

1. 1 回目: wrapper 以外の小さなネタ（例: `automation` か `issue-to-pr` の README とコードの食い違いの修正）。`--verify` は対象のテスト
2. 2 回目: wrapper 自身の小さなネタ（例: `runs.py` の表示の改善、エラーメッセージの改善）。`--verify-preset wrapper`

それぞれ findings を書き、取り込むか捨てるかをユーザーに確認する。2 回分の findings を元に、backlog の優先順位と、このプランの残り（Step4 の「検証の失敗で止めるか・前進判定に使うか」など保留した決定）を直す。

## 読むべきファイル・実行推奨Grep

**手順を確認するため（優先度: 高）**

- 読む: `.claude/skills/wrapper-dogfood/SKILL.md` — この手順どおりに進め、手順の分かりにくさ自体も findings に入れる
- 読む: `wrapper/dogfood/backlog.md` — ネタの候補

**記録を読むため（優先度: 高）**

- 実行: `cd wrapper && uv run python runs.py show <run_id>` と `--iteration N --events --prompt`
- 実行: `git -C <worktree> log --format='%h %s%n%(trailers)' dogfood/<slug>`

## 触るファイル

### 新規

- `wrapper/dogfood/findings/<run_id>.md` × 2

### 変更

- `wrapper/dogfood/backlog.md` — findings からのネタ、優先順位
- `.claude/skills/wrapper-dogfood/SKILL.md` / `references/*` — 使ってみて分かった手順の不足
- このプランの各ステップ（保留した決定の確定、または後続プランへの切り出しの記録）
- 取り込むと決めた成果物（ネタ次第。ユーザーの確認後に `committing` でコミット）

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                    | 理由                                                                                                     |
| ------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| 着手の前に、Step1〜5 が `mac` にコミット済みであることを確かめる                                                                                        | worktree は `--base HEAD` から作るので、未コミットの変更（スキル・`runs.py` など）は worktree に入らない |
| 1 回目は wrapper 以外のネタにする。`--verify-preset <pkg>`（`PYTHONPATH` 付き）を使う                                                                   | 最初から wrapper 自身を直すと、ワークフローの欠陥と、直される側の変更の影響が混ざる                      |
| 実 API での実行の前に、ユーザーに課金と対象ネタを確認する                                                                                               | 課金を伴う外向きの操作                                                                                   |
| このステップで見つけた不足は、ここで直さずに findings・backlog へ入れる。致命的なもの（記録が取れない、コミットが壊れる）だけは該当ステップに戻って直す | 1 回目の目的は「回るか」と「何が足りないか」を知ること。直しはドッグフーディング自体のネタにする         |

- haiku が todo.json を絶対パスで書けない・workdir の外を指すなどの既知の癖（`todo_runner.py` のプロンプトのコメント）は、findings の「プロンプト」に分類する。
- 取り込んだ成果物のコミットは `mac` ブランチへの通常のコミット（lefthook あり）。dogfood ブランチのコミットとは別物として扱う。

## ルール更新ポイント

- 手順の不足は `.claude/skills/wrapper-dogfood/SKILL.md` に反映する
- 保留した決定（検証の失敗の扱いなど）を確定させたら、該当する `wrapper/workflows/*/AGENTS.md` を更新する（機能を変える場合は新しいプランに切り出す）

## 進め方

- **実行主体**: メインのエージェント（スキルを使う側として）。実行はバックグラウンドで起動し、終わってから記録を読む。
- **TODO化**: 「1 回目の実行と findings」「2 回目の実行と findings」「backlog・スキル・プランの手直し」の 3 項目。

## 実行中に判明した変更

- 2 回目のネタは「run_id が 0 件・複数件のときの候補」から 0 件だけに絞った（複数件はすでに候補を出していた）。1 回目は README とコードが一致していて差分 0。詳細は [progress/99-completion.md](progress/99-completion.md)
- Step4 の保留（検証の失敗で止めるか・前進判定に使うか）は確定しない。2 実行とも検証は pass で判断材料が無いため、backlog の「検証の失敗の扱い」に残した
