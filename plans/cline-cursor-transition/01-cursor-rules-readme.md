---
type: Plan Step
---

# Step 1: `.cursor/rules/README.md` を移す

> [00-overview.md](00-overview.md) の続き。

## やること

`.cursor/rules/README.md` を `.cursor/README.md` に移し、`.cursor/rules/` を空にする。`grok` は `.cursor/rules/` 直下の `*.md` を、毎回のセッションで全文読む（[公式文書](https://docs.grok.com/build/features/project-rules)）。今の README は「`.md` は rules として解釈されない」と書いており、端末版では正しくない。

## 読むべきファイル・実行推奨Grep

**参照を漏らさないため（優先度: 高）**

- 読む: `.cursor/rules/README.md` — 移すときに、相対リンクの深さが変わる
- Grep: `cursor/rules/README`（全サブモジュール）

**生成の流れを確かめるため（優先度: 中）**

- 読む: `registry/ai-tools.yaml` の `cursor` — 説明文が README の「AIツールごとの設定」に出る

## 触るファイル

### 新規

- `.cursor/README.md` — 移動先。`.md` の扱いが Agents Window（無視）と `grok`（毎回読む）で違うことを書く

### 変更

- `.cursor/rules/README.md` — 削除
- `registry/ai-tools.yaml` — README への参照先。`rules_from_agents_md.output_dir` は変えない
- `README_EN.md` — 参照があれば直す

`README.md` の該当の節と、ルートの `ai-tools.yaml` は生成物なので、手で直さない。

## 決定事項・注意点／落とし穴

| 決定                                        | 理由                                                                     |
| ------------------------------------------- | ------------------------------------------------------------------------ |
| 説明は残し、場所だけを変える                | 空にしている理由が無いと、また生成したファイルが置かれる                 |
| `agents-rules -t cursor` の出力先は変えない | 出力は `.mdc` で、このリポジトリでは実行しない。ほかの利用者には影響する |

- サブモジュールの中に参照があったら、ここでは直さず、`skills/` は `plans/cursor-docs-grok-build.md` で、ほかは報告事項に書く。

## ルール更新ポイント

- `.cursor/README.md`: `.cursor/rules/` には `.mdc` も `.md` も置かない。

## 作業単位

- [ ] 移動と参照の修正

## 進め方

- **実行主体**: メインエージェント。
