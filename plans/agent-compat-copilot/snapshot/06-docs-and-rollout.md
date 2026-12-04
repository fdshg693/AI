---
type: Plan Step
status: ready
---

# Step 6: 資料の更新とアンブレラへの導入

> [00-overview.md](00-overview.md) の続き。03〜05 の完了後。

## やること

Copilot 対応を資料と使い方スキルに反映し、アンブレラで Copilot のフックを入れられるようにする。範囲外とした後続候補（`scoped_rules` の instructions 変換など）を記録する。

## 読むべきファイル

- 資料: `agent-compat/README.md`・`AGENTS.md`、`docs/differences/copilot.md`・`index.md`、`formats/copilot/README.md`
- 使い方スキル: `_plugin/agent-compat-tools/skills/agent-logs-cli/SKILL.md`（スキルは使い方と判断だけ。仕様は知識スキルへ — `maintenance/docs/tool-companion-skills.md`）
- 導入: アンブレラの `justfile`（`hooks-install`・`hooks-update`・`sub-agent-hooks-update`）、`.claude/skill-tools.hooks.example.yaml`

## 触るファイル

- 変更: `agent-compat/docs/differences/copilot.md`・`index.md`（フック・ログの行）
- 新規: `agent-compat/formats/copilot/hooks/`（Copilot 形式の hooks 設定の最小サンプル。ファイル名は `AGENTS.md` 等を避ける）と `formats/copilot/README.md` の表
- 変更: `agent-compat/_plugin/agent-compat-tools/skills/agent-logs-cli/SKILL.md`（対象ツール・`--tool copilot`）
- 変更: アンブレラの `.claude/skill-tools.hooks.example.yaml`（copilot の選択例）、必要なら `justfile`
- 変更: アンブレラの `.gitignore`（44〜50 行目付近の他エージェント分に並べて `.github/hooks/agent-tooling.json`・`.github/hooks/agent-tooling/`）。`sub-agent-hooks-update` で copilot を各サブモジュールにも配るなら、各サブモジュールの `.gitignore` も
- 変更: `plans/` に後続候補をラフプランとして 1 ファイル（`rough/`）

## 決定事項・注意点

- フォーマットのサンプルは「Copilot に読ませて初めて意味がある実物」だけ。説明は知識スキルに置く（agent-compat の約束）。
- このリポジトリ自身に `.github/hooks/` を置くと、Copilot で開いたとき実際に走る。アンブレラへの導入は gitignore 済みの成果物（`.github/hooks/agent-tooling.json`・`.github/hooks/agent-tooling/`）として `skill-tools` 経由で行い、手でコミットしない。
- Copilot はアンブレラの `.claude/settings.json` の Claude 用フックも読む（01）。いまの `command`+`args` 形式では走らないが、Copilot のログに失敗が残る。Claude 用フックだけを Copilot から外す設定は無い（リポジトリ設定の `disableAllHooks` は Copilot 用を含む全ソースを止める）ので、後続候補として「Copilot から読まれる Claude 用フックの扱い」を `rough/` に記録する。
- `scoped_rules` の後続候補（`.claude/rules` → `.github/instructions/*.instructions.md` の変換）は、Copilot が `.claude/rules/**/*.md` を直接読むので不要になった。`paths:` frontmatter を尊重するかだけ実機で確かめ、尊重しない場合だけ記録する。

## ルール更新ポイント

- `agent-compat/AGENTS.md`「このフォルダの責務」に変更は不要の見込み。対象ツール一覧を持つ文書（README・hooks/agent-tooling/AGENTS.md・logs/agent-logs/README.md）は 03・05 で更新済みかを確認するだけ。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 資料・サンプル・使い方スキルで 1 TODO、アンブレラ導入と動作確認で 1 TODO。最後に完了記録を `progress/99-completion.md` に書いて overview を `implementing-done` にする。
