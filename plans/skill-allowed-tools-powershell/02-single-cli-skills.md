---
type: Plan Step
status: implementing-done
---

# Step 2: 単体の CLI を呼ぶスキルを直す

> [01-research-reproduce.md](01-research-reproduce.md) で「A は拒否、B は許可」になったので行う。

## やること

- `inspecting-python-libraries` の `allowed-tools` に、今の `Bash(...)` と同じパターンの `PowerShell(...)` を足し、`meta.version` を 1 つ上げる。
- 残り 6 件は任意のコードを動かせる許可なので、Step 3 の広い許可の 5 件とまとめてユーザーに確認し、認められたものだけ同じように直す。
- `inspecting-python-libraries` を Step 1 と同じ引数で動かし、スキル名を出さない依頼でも `pyinspect` が拒否されずに最後まで進むことを確かめる。
- 残っているフィードバックを `skill-tools feedback resolve` で解決済みにする。

## 結果

2026-12-23、Claude Code 2.1.354。詳細は [progress/02-single-cli-results.md](progress/02-single-cli-results.md)。

- 残り 6 件は、すべて足すことをユーザーが認めた。
- 7 件とも、`dontAsk` で PowerShell からのコマンドが許可された。本文のコマンド例は PowerShell でもそのまま動く形なので直していない。
- `ai-tools-knowledge` は対象から外さない。Copilot の公式文書に、`allowed-tools` の知らない値で読み込みに失敗するという記述は無く、`Bash(...)` の形はすでに配っている。Copilot での実機確認はしていない。

## 読むべきファイル・実行推奨Grep

**今の許可の範囲を確認するため（優先度: 高）**

- Grep: `^allowed-tools` を 7 件の `SKILL.md` に対して — 書式（引用符・空白区切り・カンマ区切り）がファイルごとに違うので、そのファイルの書式に合わせる
- 読む: 各 `SKILL.md` の本文のコマンド例 — `VAR=x cmd` や `$(...)` など、PowerShell では動かない例が無いか

**変更の手順を確認するため（優先度: 中）**

- 読む: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md`・`maintenance/docs/skill-md-commits.md` — 下流の確認と版の上げ方
- 読む: `agent-compat/docs/differences/copilot.md` — `ai-tools-knowledge` は Copilot にも配られ、Copilot も `allowed-tools` を読む

## 触るファイル

### 変更

- `tools/_plugin/my-tools/skills/inspecting-python-libraries/SKILL.md` — `pyinspect`
- `tools/_plugin/my-tools/skills/interactive-cli-wrapper/SKILL.md` — `icw`・`agent`
- `skills/plugins/ai-tools-knowledge/skills/cline-cli-use/SKILL.md` — `cline`
- `skills/plugins/ai-tools-knowledge/skills/cursor-cli-use/SKILL.md` — `agent`
- `skills/plugins/cc-knowledge/skills/claude-cli-use/SKILL.md` — `claude`
- `skills/plugins/doc-tools/skills/writing-mermaid-diagrams/SKILL.md` — `pnpm dlx`
- `skills/plugins/doc-tools/skills/marp-deck/SKILL.md` — `pnpm dlx`
- `plans/skill-dogfooding-fixes/rough/01-initial-idea.md` — 拒否リストの検討に `PowerShell(...)` も要ることを 1 行追記
- `tools/skill-tools/fb/skills/inspecting-python-libraries/20261223-113242-fb.md` — `feedback resolve` が書き換える

## 決定事項・注意点／落とし穴

| 決定                                                                | 理由                                                                                     |
| ------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| 確認では、`claude`・`agent`・`cline`・`pnpm dlx` も足すことを勧める | 同じコマンドが Bash ツールからはすでに許可されていて、これらはスキルの中心の手順でもある |
| 本文のコマンド例は、PowerShell で動かないものだけ直す               | 許可の変更と本文の書き直しを混ぜない                                                     |

- `Bash` の拒否ルールで `claude` などを止めている利用者は、PowerShell ツールを明示的に有効にしていると、この変更で PowerShell から通るようになる。`PowerShell` の拒否ルールがあればそちらが優先される。
- `.claude/skills/` の `inspecting-python-libraries` は `skill-tools` が入れたコピー。直接編集せず、原本のコミット後に `skill-tools skills update <スキル名>` で更新する。
- Copilot が `PowerShell(...)` をどう扱うかは確かめていない。`ai-tools-knowledge` を直す前に GitHub のドキュメントで `allowed-tools` の扱いを調べ、読み込みに失敗すると分かったら、Step 3 の分も含めて `ai-tools-knowledge` を対象から外す。
- `plans/skill-dogfooding-fixes/` は `claude-cli-use` の許可による入れ子実行を扱う。拒否リストを直すときは `PowerShell(claude *)` も考える必要があるので、このステップの完了時に同プランへ 1 行書き足す。

## ルール更新ポイント

このステップでは無し。書き方の規約は Step 3 でまとめて書く。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: `tools/` のコミット、`skills/` のコミット、アンブレラのポインタ更新の 3 項目。先に `inspecting-python-libraries` を直して実機で確かめ、ユーザーに確認してから残り 6 件へ進む。
