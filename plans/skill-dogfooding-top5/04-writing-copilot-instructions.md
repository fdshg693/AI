---
type: Plan Step
status: implementing-done
---

# Step 4: writing-copilot-instructions の周回

## やること

`skills/plugins/ai-tools-knowledge/skills/writing-copilot-instructions/SKILL.md`（`.github/copilot-instructions.md`・`.github/instructions/*.instructions.md`・`AGENTS.md` を書く・直す）を [skill-dogfooding](../../maintenance/plugin/skills/skill-dogfooding/SKILL.md) の 2〜5 節で 1 周する。

シナリオ案:

1. スキル名なし: 「このリポジトリの TypeScript ファイルにだけ効く Copilot 向けの指示を足したい。ファイルの置き場所と frontmatter を決めて、中身の案を出して」
2. 中心の手順: 「このリポジトリの `AGENTS.md` を元に、Copilot code review と cloud agent の両方で効く指示ファイルの構成案を出して」— `--add-dir` でアンブレラを読ませる。書き込みはさせず、案だけ出させる（アンブレラには `.github/copilot-instructions.md`・`.github/instructions/` が無く、`AGENTS.md` がある状態）

## 読むべきファイル・実行推奨Grep

**シナリオを作るため（優先度: 高）**

- 読む: 対象 `SKILL.md`（132 行）— ホスト別（VS Code・GitHub.com・code review・CLI）の対応表と `applyTo` の書き方
- 読む: アンブレラの `AGENTS.md` と `.github/`（`copilot/settings.json` など）— シナリオ 2 の材料。Copilot の指示ファイルは置いていない

**依存先の変化を確かめるため（優先度: 中）**

- 実行: `git -C skills log --oneline -- plugins/ai-tools-knowledge/skills/github-copilot-docs plugins/ai-tools-knowledge/skills/vscode-copilot-docs`
- `vscode-copilot-docs` は 2026-11-19 に周回済み（台帳 `fixed`, skills@006d4b4）。その修正内容と本スキルの記述が食い違っていないかを見る

## 触るファイル

### 変更（`needs-fix` のときだけ）

- `skills/plugins/ai-tools-knowledge/skills/writing-copilot-instructions/SKILL.md` — 修正と `meta.version` のバンプ（1.0.2 → 1.0.3）
- `maintenance/skill-risk/dogfood.yaml` — 必ず

## 決定事項・注意点／落とし穴

| 決定                                                                                            | 理由                                |
| ----------------------------------------------------------------------------------------------- | ----------------------------------- |
| `--plugin-dir skills/plugins/ai-tools-knowledge`、`--expect-skill writing-copilot-instructions` | 最初の `.claude-plugin/plugin.json` |
| シナリオ 2 は `--add-dir /home/seiwan/C/AI` で読むだけ。`Write`・`Edit` は渡さない              | アンブレラを書き換えさせない        |
| Step 3 で `github-copilot-docs` のスナップショットを取り直したなら、それを使う                  | 同じ依存先を 2 回更新しない         |

- このリポジトリでは各ツール向けのルールを `AGENTS.md` から生成する運用（`agents-rules` CLI）。シナリオ 2 の回答が「指示ファイルを手で足す」案でも、それはスキルの問題ではなくリポジトリ固有の事情なので改善の材料にしない。`AGENTS.md` を Copilot がどのホストで読むかの説明が正しいかを見る。

## ルール更新ポイント

- なし。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: vscode-copilot-docs の前回修正との突き合わせ + 概要「進め方」の共通 TODO。

## 実行中に判明した変更

- 判定 `needs-fix` → `fixed`（`skills@ee04675`、1.0.3）。シナリオ 2 件とも自動起動した。シナリオ 1 は `.github/instructions/typescript.instructions.md` と `applyTo` を正しく案内した。シナリオ 2 では、どのホストが `AGENTS.md`・path-specific instructions を読むかが本文に無く、docs.github.com を取りに行った。公式の対応表（`/en/copilot/reference/custom-instructions-support`）で裏を取り、ホスト別の取り違えやすい点を 1 節に足した。あわせて、5 節の「GitHub.com の Chat に添付して確認」では path-specific instructions・`AGENTS.md` を確かめられないため、code review は PR の head ブランチで試す確認手段に直した。
- 修正後の再実行で、公式ドキュメント自体の食い違いが見つかった。GitHub.com の Chat は対応表では repository-wide だけだが、`concepts/response-customization` の優先順位の説明には path-specific と `AGENTS.md` も並ぶ。本文は食い違いを明記し、Chat に効く前提にしない書き方にした。もう一度走らせ、ホスト別の説明が対応表どおりで、食い違いの指摘も出ないことを確かめた。
- `vscode-copilot-docs` の前回修正（skills@006d4b4、抜粋の作り直し）と本文の記述に食い違いは無かった。`github-copilot-docs/output/llms.txt`（2026-12-17 取得）は instructions の個別ページを載せていないため比較に使わず、`upstream-docs-sync` は走らせていない。
- 隔離セッションの `curl` が拒否されたのは既定の許可によるもので、スキルの不具合ではない（web-fetch で代用した）。
- 対象外の古い記述は見つからなかった。
