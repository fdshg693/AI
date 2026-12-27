---
type: Design Decision
title: tools/llm/aimファミリーによる軽量AI自動化
description: Explains this repository's preference for automating repetitive, judgment-light text tasks (summarizing files, batch-answering the same question across many files, filling in SKILL.md metadata) with the lightweight tools/llm/aim family (aim) instead of a full AI coding tool session, and when fanning a prompt out across many paths in parallel is the right lever. Use when a task is "run the same simple prompt over N files/dirs" or "choose an aim model for a one-shot text task" and a full agentic session would be overkill.
tags: [tools, repo-wide]
generated: { by: reference_agent/cline-glm-5.2, at: 2026-08-09T14:39:30Z }
status: stable
---

# tools/llm/aimファミリーによる軽量AI自動化

このリポジトリは、判断の軽い反復的なテキストタスク（ファイルの要約、複数ファイルへの同一質問、`SKILL.md`メタデータの補完）を、AIコーディングツールのセッションを1つ立ち上げるのではなく、`tools/llm/aim`ファミリー（`aim`）で処理する方針を取る。エージェント的なオーバーヘッド（ツール呼び出し、複数ターンの文脈保持）が要らないタスクにはこちらの方が軽く速い。

## 役割分担

- **`aim`**（[tools/_plugin/my-tools/skills/aim-cli](../../tools/_plugin/my-tools/skills/aim-cli/SKILL.md)） — エージェント機能もsystemプロンプトも持たない軽量CLI。OpenAI・Anthropic・Google Gemini・OpenRouter・Ollamaに直接つなぐ（使うプロバイダは略記ごとに`models.json`で決まる）。既定は単発で、`--session-id`を付けるとローカルログの過去のやり取りを引き継いで会話を続けられる。`--prompt`内の`@path`でファイル/ディレクトリ内容を取り込む。`--parallel`で複数`--prompt`を並列に投げ、プロンプトごとの応答を返す（ジョブどうしは独立。例: `ms-learn`スキルの`digest.md`が`mslearn`の大量検索結果を並列にAI抽出する）。略記の正本は各PCの`tools/llm/aim/models.json`（gitignore。`aim --list-models`で確認）。省略時はその`default`。特定略記をリポジトリの基本線にしない。どの略記を選ぶかは`aim --ai-help`の description と当該スキルを見る

## このリポジトリ自身も実際に使っている

`skill_meta_field_fill.py`（[skill-meta-fields](./skill-meta-fields.md)）は、各`SKILL.md`をエージェントに1件ずつ読ませて判断させる代わりに、`aim`でスキルディレクトリを`@path`として投げて`meta:`の値を埋める。

## 使い分けの目安

- **aimファミリーへ**: タスクがステートレス（前のターンを覚える必要がない）、プロンプトが対象間でほぼ同一、必要な判断が1回のモデル呼び出しに収まる
- **エージェント/サブエージェントへ**: ツール呼び出しが要る、中間結果に依存する多段推論が要る、ファイルの書き込み・編集そのものを行わせたい

## モデル階層の選び方

省略時は、その PC の `models.json` の `default` に任せる。別の略記が要るときだけ `--model` に渡す。使える略記は `aim --list-models`。コストと精度の使い分けは各モデルの `description`（`aim --ai-help`）を見て決める。特定の略記を、どの PC でも使える基本線として書かない。判断の入口は [aim-cli](../../tools/_plugin/my-tools/skills/aim-cli/SKILL.md)。

## 関連

- [tools/_plugin/my-tools/skills/aim-cli](../../tools/_plugin/my-tools/skills/aim-cli/SKILL.md) — `aim`自体の使い方・`@path`/`--parallel`。略記は `aim --ai-help` と各 PC の `models.json`
- [skill-meta-fields](./skill-meta-fields.md) — このリポジトリ自身がaimを使っている例

## このドキュメントの位置づけ

`maintenance/plugin/`はこのリポジトリ自身のメンテナンス用であり、ユーザー向けプラグインではない。既存方針に従い、この内容を`ai-tools.yaml`へ登録しないこと。詳細は[ai-tools-config](./ai-tools-config.md)参照。
