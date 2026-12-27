---
type: Plan
status: ready
order: 2/2
depends_on:
  - ../chat-skills-setup/00-overview.md # Step 2（サブモジュールの作成）まで完了していること
steps: # 上から実行順
  01-research-official-docs: todo
  02-probe-kit: todo
  03-run-probes: todo
  04-authoring-guide: todo
  05-first-skills: todo
  99-wrap-up: todo
---

# AI チャットの実行環境を検証し、チャット用スキルを作る - 概要

> サブモジュールができるまでの仮置き。[chat-skills-setup の Step 2](../chat-skills-setup/02-create-submodule.md) で `chat-skills/plans/` へ移す。以下のパスは `chat-skills/` からの相対。

## 要件

- Claude・Gemini・ChatGPT のブラウザ版のチャットで、スキルが何に頼れるか（ファイル、永続性、コマンド実行、パッケージ導入、ネットワーク）を、ユーザーに手順を示して実際に確かめる。
- 結果をもとに、チャット用スキルの書き方を決め、最初のスキルを作る。
- 公式の説明と実際の動きを分けて記録し、いつ・どのプランで確かめたかを残す。

## 対象外

- 3 つ以外のチャット、デスクトップアプリ、モバイルアプリ、API
- アプリの個別機能のスキル化（[ラフプラン](../chat-app-features/rough/01-initial-idea.md)）

## 実装ステップ

1. [01-research-official-docs.md](01-research-official-docs.md) — 公式の説明を調べ、確かめる項目を絞る
2. [02-probe-kit.md](02-probe-kit.md) — ユーザーがチャットに貼る検証の一式を作る
3. [03-run-probes.md](03-run-probes.md) — ユーザーと一緒に 3 アプリで実行し、記録する
4. [04-authoring-guide.md](04-authoring-guide.md) — チャット用スキルの書き方と届け方を決める
5. [05-first-skills.md](05-first-skills.md) — 最初のスキルを作り、3 アプリで試す
6. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

## 主要な決定事項

| 決定                                                                                               | 理由                                                                                                               |
| -------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| 検証はユーザーが自分のブラウザで行い、エージェントは手順の提示と記録をする                         | ログインが要り、プランや設定で結果が変わる。ユーザーが契約している環境の事実が知りたい                             |
| 結果に「公式」「実測」「AI の自己申告」の区別を付け、自己申告だけの項目は未確認として扱う          | チャットの AI は、自分の環境について事実と違う答えをすることがある。コマンドの出力や、別の会話で開けたかで確かめる |
| 環境の事実は `environments/` に 1 アプリ 1 ファイルで持ち、スキル本文には書き写さない              | 月単位で変わるので、直す場所を 1 つにする                                                                          |
| スキルは「会話だけで成り立つ」を最低線にし、実行環境が要る部分は、無いときの代わりの手順を持たせる | 同じアプリでもプラン・設定で実行環境の有無が変わる                                                                 |

## 変更/新規ファイル一覧

### 新規

- `environments/README.md`・`environments/claude.md`・`environments/chatgpt.md`・`environments/gemini.md`
- `probes/`（検証の手順・貼り付ける文・検証用スキル）
- `docs/writing-chat-skills.md`
- `skills/<name>/`（最初のスキル）

### 変更

- `README.md`・`AGENTS.md`

## ルール更新ポイント

- `AGENTS.md`（Step 3・4）: 環境の記録の付け方、再検証する条件、チャット用スキルの規約への入口

## 進め方

- **実行主体**: メインエージェント。ブラウザでの操作はユーザーが行う。
