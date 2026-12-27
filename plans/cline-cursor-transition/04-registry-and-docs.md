---
type: Plan Step
---

# Step 4: アンブレラの `registry/` と文書を合わせる

> [03-decide-and-split.md](03-decide-and-split.md) で決めた範囲で行う。`grok` を足さないと決めたら、「共通」だけを行う。

## やること

- **共通**: `cursor` の説明を「Grok Build（旧 Cursor）の Agents Window と旧 CLI」に直す。`grok` でこのリポジトリを開いたときの動きを、フックの文書に書く。
- **`grok` を足すとき**: `registry/ai-tools.yaml` に `grok` を足し、生成・gitignore・文書を合わせる。

着手の条件: Step 3 で書いたサブモジュールのプランが、すべて終わっていること。

## 読むべきファイル・実行推奨Grep

**足す場所を確かめるため（優先度: 高）**

- 読む: `registry/ai-tools.yaml` の `cursor` と `kilo`、`maintenance/docs/ai-tools-config.md`
- 読む: `maintenance/scripts/plugin_meta/generate/generate_readme_tools_section.py` の `DISPLAY_NAMES` — 足し忘れると `KeyError` で生成が止まる
- 読む: `registry/device-setup.yaml`・`registry/local-configs.yaml` の cursor の行、`maintenance/docs/device-setup.md`

**説明を直す所を探すため（優先度: 中）**

- Grep: `[Cc]ursor`（`maintenance/docs/`・`maintenance/plugin/`・`docs/`・`README_EN.md`）

## 触るファイル

### 変更（共通）

- `registry/ai-tools.yaml` — `cursor` の説明
- `registry/models.yaml` — `composer-2.5`・`grok-4.7-medium` の `exception` の言い方（旧プランの自社モデルの枠）。採用と ID は変えない
- `maintenance/docs/hook-distribution.md`・`maintenance/docs/model-selection.md`・`README_EN.md`

- `agent-compat/docs/differences/cursor.md`・`tools/coding-agent/agents-rules/agents_rules/targets.py` のコメント — `.cursor/rules/` の `.md` は無視されるという説明と、移した README への参照（それぞれのサブモジュールでコミットする）

### 変更（`grok` を足すとき）

- `registry/ai-tools.yaml`・`registry/device-setup.yaml`（導入・ログイン・フックの信頼）・`registry/local-configs.yaml`
- `generate_readme_tools_section.py`、`.gitignore`（`.grok/` の生成物）
- `maintenance/docs/ai-tools-config.md`・`claude-code-first-skills.md`、`maintenance/plugin/skills/discovering-skills/patterns/cross-tool-porting.md`
- `maintenance/plugin/skills/upstream-docs-sync/`（`targets.toml`・`README.md`）

## 決定事項・注意点／落とし穴

| 決定                                           | 理由                                                                                   |
| ---------------------------------------------- | -------------------------------------------------------------------------------------- |
| スキルを `.grok/skills/` にコピーしない        | `grok` は Claude Code のプラグインとスキルをそのまま読む。コピーすると同じスキルが並ぶ |
| Cursor の complex は `gpt-6.2-sol-high` のまま | 旧プランを続けるので、他社モデルの枠が使える                                           |

- `registry/models.yaml` は [clinepass-end.md](../clinepass-end.md) も変える。同じ日に行うなら、先に終えた方をコミットしてから始める。
- X のサブスクリプションに切り替えたときは、Cursor のモデルの選び方をやり直す（他社モデルが枠の外の従量になる）。`model-selection.md` の例外の節に 1 行書いておく。

## ルール更新ポイント

- `maintenance/docs/hook-distribution.md`: `grok` がどのフックを読むか、`/hooks-trust` が要ること、対策の内容
- `maintenance/docs/model-selection.md`: 契約を替えたときに見直す点

## 作業単位

Step 3 の後に決める。

## 進め方

- **実行主体**: メインエージェント。
