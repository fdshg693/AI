---
type: Plan Step
status: planning-breakdown
---

# Step 5: スキル本文・ルールに FB の運用を書く

> [00-overview.md](00-overview.md) の続き。[skill-tools 0.16.0 で入った FB の frontmatter](../../maintenance/docs/tool-companion-skills.md#使い方フィードバックskill-tools-feedback) と [04-telemetry-client.md](04-telemetry-client.md) の挙動が確定してから書く。

## やること

- `skill-tools-cli` の SKILL.md の `feedback` 節に次を書く:
  - スキルの説明（SKILL.md の手順・判断基準・コマンド例）と実挙動のずれ・誤り・抜けに気づいたら、作業の区切りを待たず**その場で** FB を記載する。
  - 記載前に `skill-tools feedback list <name>` で既存 FB のタイトルを確認し、同じ指摘があれば新規に書かない（追記したい事実がある場合だけ、既存タイトルに触れて新規に書く）。
  - `feedback add --title` で一覧で判別できる短いタイトルを付ける。
  - FB は既定で収集 API にも送られる（ユーザー名・スキルのバージョン付き）。本文に秘密・絶対パス・顧客情報を書かない。止め方は `docs/telemetry.md`。
- `meta.version` を上げる（`just --justfile maintenance/scripts/justfile skill-version-bump`）。
- スキルの `README.md`（設計判断）に「なぜ即時 FB・事前の重複確認にしたか」を 1〜2 行足す。
- `maintenance/docs/tool-companion-skills.md` の FB 節を frontmatter・`feedback list`・送信に合わせて更新する。

## 読むべきファイル

**今の文言を確認するため（優先度: 高）**

- 読む: `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` の「`feedback` — 使い方フィードバックを残す」節と frontmatter の `description`・`meta`
- 読む: `tools/_plugin/my-tools/skills/skill-tools-cli/README.md` の「使い方フィードバック」節 — 「FB 導線はこのスキルだけが持つ」方針
- 読む: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md` — スキル変更時の手順（version bump・カタログ再生成）

**規約を確認するため（優先度: 中）**

- 読む: `maintenance/docs/tool-companion-skills.md` の FB 節
- 読む: `registry/meta_field.yaml` — `meta` の変更が要るか（要らなければ version だけ）

## 触るファイル

### 変更

- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` — 即時 FB・事前の `feedback list`・`--title`・送信の注意。`meta.version`
- `tools/_plugin/my-tools/skills/skill-tools-cli/README.md` — 設計判断
- `maintenance/docs/tool-companion-skills.md` — `feedback list` で重複確認してから書く運用（形式・送信の記述は Step2・Step4 で更新済み）
- `tools/_plugin/my-tools/skills/CATALOG.md` — description を変えた場合に再生成
- アンブレラ `AGENTS.md` — 冒頭の確認で「AGENTS.md にも書く」になった場合のみ 1 行

## 決定事項・注意点／落とし穴

- **着手前にユーザー確認**: 「即時 FB」の指示を `skill-tools-cli` だけに書くか、アンブレラ `AGENTS.md` にも 1 行足すか。`skill-tools-cli` だけでは他スキル使用中に効かない（依頼の「スキルの説明で不具合を見つけたら」を満たしきれない）。`AGENTS.md` は全エージェントのコンテキストに常時載る。個別スキルには書かない（既存方針「FB 導線はこのスキルだけが持つ」）。
- スキル本文にスキル外のパス（`docs/telemetry.md` のリポジトリ内パスなど）を書かない。止め方は環境変数名と `skill-tools config show` で示し、ドキュメントの所在は README 側に書く。
- 「その場でスキルを自動改稿しない」既存の指示とは矛盾しない（記載は即時、改稿は別作業）ことを文面で明確にする。
- frontmatter（description 等）を変えたら `meta.version` を上げないと pre-commit の version bump チェックで落ちる。

## 計画との差分

- Step4 の実装（2026-12-19）: 送信の止め方（`telemetry: {enabled: false}`・`SKILL_TOOLS_TELEMETRY_DISABLE=1`）は、SKILL.md の `projects` 節に記載済み（`meta.version` 1.3.2）。`feedback` 節には、本文が送られることと書いてはいけないものだけを足す。

## ルール更新ポイント

- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`（このステップ）: 上記の運用
- `maintenance/docs/tool-companion-skills.md`（このステップ）: FB の形式と運用

## 進め方

- **実行主体**: メインが書く。
- **TODO化**: (1) SKILL.md + README + version bump、(2) tool-companion-skills.md の 2 TODO。
