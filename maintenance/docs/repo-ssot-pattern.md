---
type: Design Decision
title: SSOT+生成によるドリフト防止パターン
description: Explains this repository's habit of designating one explicitly-edited file as the single source of truth for a cross-cutting concern (which AI-tool plugins exist, what a SKILL.md meta field means) and regenerating every derived file from it via a script, rather than letting the same fact live in multiple hand-maintained places. Use when introducing a new fact that needs to stay consistent across several files, wondering which file is authoritative when two disagree, or deciding whether to hand-edit a file marked "DO NOT EDIT MANUALLY".
tags: [repo-wide]
generated: { by: reference_agent/cline-glm-5.2, at: 2026-08-09T14:39:30Z }
status: stable
---

# SSOT+生成によるドリフト防止パターン

このリポジトリは、複数ファイルにまたがって一致していてほしい事実（どのAIツールがどのプラグインを持つか、`SKILL.md`の`meta:`各フィールドの意味）を、**1つの手編集ファイルをSSOTとし、そこから派生ファイルをスクリプトで再生成する**という形で扱う。同じ事実を複数箇所に手で書き写さない。

## 現在のSSOT

| SSOT                                                        | 扱う事実                                                                                                        | 詳細ドキュメント                                                                                     |
| ----------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| [`ai-tools.yaml`](../../registry/ai-tools.yaml)             | どのツールがどのプラグインを持つか、各ツールのマーケットプレイス/スキルカタログ/README節の生成元                | [ai-tools-config](./ai-tools-config.md)                                                              |
| [`meta_field.yaml`](../../registry/meta_field.yaml)         | `SKILL.md`frontmatterの`meta:`各サブフィールドの意味・書式・デフォルト値                                        | [skill-meta-fields](./skill-meta-fields.md)                                                          |
| [`repo-tools.yaml`](../../registry/repo-tools.yaml)         | スキルがCLIインストール前提として依存する`tools/`配下ツールの名前とパスの対応                                   | [repo-tools-config](./repo-tools-config.md)                                                          |
| [`repo-hooks.yaml`](../../registry/repo-hooks.yaml)         | 配布するエージェントフックのカタログ（agent-tooling が `hook.yaml` 群から生成する `catalog.json`）の所在        | [hook-distribution](./hook-distribution.md)                                                          |
| [`repo-templates.yaml`](../../registry/repo-templates.yaml) | 配布するテンプレートの置き場所（`templates/core`）。版と配り方は各テンプレートの `template.toml` が持つ         | [skill-tools-contract](./skill-tools-contract.md#7-repo-templatesyaml-と-templatetoml--テンプレート) |
| [`local-configs.yaml`](../../registry/local-configs.yaml)   | コミットしないローカル設定ファイルと example の対応、追跡を禁じる名前のパターンと例外（生成ではなく検査の入力） | [repo-layout](./repo-layout.md#ローカル設定ファイル)                                                 |
| [`models.yaml`](../../registry/models.yaml)                 | 役割ごとの採用モデル、コア／ツールごとの指定 ID、退役 ID（生成ではなく検査の入力）                              | [model-selection](./model-selection.md)                                                              |
| [`device-setup.yaml`](../../registry/device-setup.yaml)     | 端末ごとに要る設定、確かめ方、直し方。設定が要らないと確かめたものと理由                                        | [device-setup](./device-setup.md)                                                                    |
| [`versions.yaml`](../../registry/versions.yaml)             | 版と依存の更新の基準、使わない版、例外と見直し日、月次から外す依存（生成ではなく検査の入力）                    | [dependency-policy](./dependency-policy.md)                                                          |

SSOT yaml は `registry/` にまとめる（サブモジュール単体で開いたときも Junction 1 本で参照できるように）。ルート直下の `ai-tools.yaml`・`repo-tools.yaml`・`repo-workflows.yaml`・`repo-hooks.yaml` は旧 skill-tools 向けの生成コピーで、SSOT ではない（[skill-tools-contract](./skill-tools-contract.md)参照）。

## 共通の形

1. **1つの手編集ファイル**をレビュー対象のdiffに残す。`rglob`等の自動検出ではなく明示列挙にするのは、追加・削除のドリフトをdiff上で見えるようにするため
2. **1本以上の`generate_*.py`**が、共有のロード経路（`ai_tools_config.py`の`load_tool`/`load_config`、`meta_field.yaml`を読むコード）だけを通してSSOTを読む。パスやメタ情報をスクリプト側にハードコードしない
3. 派生ファイルには`DO NOT EDIT MANUALLY`の注記を入れ、**マージではなく丸ごと再生成**する
4. 再生成は`lefthook.yml`のpre-commitに組み込み、コミットを跨いで派生ファイルが古くなることを防ぐ（[lefthook-automation](./lefthook-automation.md)参照）

## 一覧の並び順

同じ種類の項目が並び、名前で引くだけの一覧は、文字コードの昇順（Python の `sorted()`。大文字小文字を区別）に並べる。追加位置が一意に決まり、複数の端末やエージェントが末尾に追記して起きるマージ競合が減る。対象は次の 2 つで、[`check_yaml_keys.py`](../scripts/check/check_yaml_keys.py) の `ORDERED_LISTS` に宣言し、pre-commit と CI で検査する（同じ値の重複も違反）。自動修正はしないので、表示された位置へ手で移す。

- `repo-tools.yaml` の `tools`（キー名の順）
- `local-configs.yaml` の `local_configs`（`path` の順）

記載順に意味がある一覧は並べ替えない。見出しコメントで分類しているもの（`device-setup.yaml`・`models.yaml`・`versions.yaml`）、記載順が生成物の表示順になるもの（`ai-tools.yaml`・`meta_field.yaml`）、手順や実行順を表すもの（`repo-workflows.yaml`・`lefthook.yml`・CI の YAML）がこれに当たる。項目の中のフィールド順も検査しない。

## 気づいたときにやること

- `DO NOT EDIT MANUALLY`と書かれたファイルを手で直そうとしている、または同じ事実（プラグイン名、フィールドの意味）を2箇所以上に手で書き足そうとしている、と気づいたら手を止める。その事実のSSOTを探し、そちらを直してから再生成する
- 2つのファイルの内容が食い違っている場合、SSOT側を正とする

## 新しい横断的な事実を導入するとき

新たに「複数の生成ファイルにまたがって一貫していてほしい事実」が出てきたら、新しい仕組みを考えるのではなく、この形を踏襲する。1つの手編集ソースファイル＋1本の生成スクリプト＋対応するlefthookジョブ、という組み合わせにする。

## 関連

- [ai-tools-config](./ai-tools-config.md) — `ai-tools.yaml`というSSOTの詳細
- [skill-meta-fields](./skill-meta-fields.md) — `meta_field.yaml`というSSOTの詳細
- [repo-tools-config](./repo-tools-config.md) — `repo-tools.yaml`というSSOTの詳細（現状はスキルが参照してよいツールの登録）
- [skill-tool-relations](./skill-tool-relations.md) — 同じ `repo-tools.yaml` の `requires_tools` に置くツール→ツールの辺
- [lefthook-automation](./lefthook-automation.md) — 再生成をコミット時に強制する仕組み
- [model-selection](./model-selection.md) — `models.yaml`というSSOTの詳細（生成ではなく検査の入力）
- [device-setup](./device-setup.md) — `device-setup.yaml`というSSOTの詳細（表の生成と、書き漏れの検査）
- [dependency-policy](./dependency-policy.md) — `versions.yaml`というSSOTの詳細（生成ではなく検査の入力）
- [skill-improving-meta-skills](./skill-improving-meta-skills.md) — 同じ「ドリフト防止」の発想をスキル・ドキュメントの品質側に適用したもの

## このドキュメントの位置づけ

`maintenance/plugin/`はこのリポジトリ自身のメンテナンス用であり、ユーザー向けプラグインではない。既存方針に従い、この内容を`ai-tools.yaml`へ登録しないこと。詳細は[ai-tools-config](./ai-tools-config.md)参照。
