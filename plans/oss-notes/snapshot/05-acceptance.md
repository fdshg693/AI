---
type: Plan Step
status: ready
---

# Step 05: 導入と利用操作を再検証する

## やること

README の手順どおりに正式版を実験用フォルダへ配置し、MVP の代表操作と、ドッグフードで修正した操作を再実行する。リポジトリルートで次を実行し、template-review の基準で全項目 A を確認する。

```bash
uv run core/oss-notes/lint_oss_notes.py --examples core/oss-notes/references
uv run .claude/skills/template-review/scripts/inspect_template.py core/oss-notes
uv run core/check_readmes.py
```

合格条件：リンク切れ、フォルダ外リンク、到達不能ファイル、未処理の `TODO:` がなく、lint の正常系と異常系を確認でき、利用操作が README とガイドだけで完了する。

## 読むべきファイル

- [.claude/skills/template-review/SKILL.md](../../.claude/skills/template-review/SKILL.md) — 評価基準。
- [03-dogfood.md](03-dogfood.md) — 再実行する操作の一覧。

## 触るファイル

- `temp/oss-notes-acceptance/`（新規、コミット対象外）— 導入先に見立てたフォルダ。
- `core/oss-notes/`（変更）— 検証で見つかった不具合の修正。

## 決定事項

- 不具合を直したら、影響する利用操作と検査を再実行して結果を残す。
- 完了記録を `progress/01-completion.md` に書いてから概要の `status` を完了にする。

## ルール更新ポイント

なし。

## 進め方

メインのエージェントが進める。1つの TODO。完了時にユーザーへ、作成したテンプレート、ドッグフードで修正した点、再検証の結果、残る制約を伝える。
