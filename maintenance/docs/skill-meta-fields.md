---
type: Repo Convention
title: SKILL.md metaフィールドのメンテナンス
description: Maintains the meta fields in this repository's SKILL.md frontmatter by using an aim script to inspect skill directories and fill missing values. Use when a skill is added or its dependencies, hooks, installation requirements, environment requirements, or repository-tool usage changes.
tags: [repo-wide]
generated: { by: reference_agent/cline-glm-5.2, at: 2026-08-09T14:39:30Z }
status: stable
---

# SKILL.md metaフィールドのメンテナンス

このリポジトリの各`SKILL.md`にある`meta:`ブロックを、スキルの実態に合わせて保守する。新しいスキルの追加、他スキル・フック・外部ツール・環境変数・このリポジトリの自作ツールへの依存関係の変更を確認したときに、明示的に呼び出す。

## フィールドの参照先

フィールドの意味、値の形式、既定値、例は、[`registry/meta_field.yaml`](../../registry/meta_field.yaml)を正とする。ここでは一覧と用途だけを要約し、詳細な定義を重複させない。

| フィールド            | 用途の要約                                                                   |
| --------------------- | ---------------------------------------------------------------------------- |
| `version`             | スキルのバージョン                                                           |
| `description`         | 人間向けの管理メモ                                                           |
| `status`              | 完成度・成熟度                                                               |
| `needs_skills`        | 無いと主な手順を終えられない他スキル（導入時に一緒に入れる対象）             |
| `needs_hooks`         | 無いと主な手順を終えられないフックの hook id（同上）                         |
| `requires_skills`     | 前提または関連する他スキル。自動では入らない                                 |
| `requires_hooks`      | 紐づくフックの要否                                                           |
| `requires_install`    | 事前インストールが必要な外部ツール                                           |
| `dependencies`        | スキル内スクリプトのライブラリ依存と外部コマンド（gh, git, uv 等）           |
| `requires_env`        | 必要な環境変数・`.env`設定                                                   |
| `requires_repo_tools` | このリポジトリの自作ツール（repo-tools.yaml のキー）への依存。任意利用も含む |
| `tag`                 | トピック横断検索用のタグ（配列）                                             |

既存値を変更するときも、まず`meta_field.yaml`を確認する。新しいフィールドや意味の変更が必要なら、SSOTを先に更新する。

`tag`は`version`/`description`と同様にAI判定の対象外（下記スクリプトが判定する新7フィールドには含まれない）で、`just skill-tags`が空配列`[]`をバックフィルするだけである。値を割り当てる場合は、必ず[`registry/skill-tags.yaml`](../../registry/skill-tags.yaml)に登録済みのタグ名から選ぶ。無制限にタグが増えるのを防ぐための一覧であり、新しいタグが必要なら先にそちらへ追加する。

## 必須の部品を書く（`needs_skills`・`needs_hooks`）

それが無いと、**`SKILL.md` の主な手順を最後まで終えられないものだけ**を書く。迷ったら書かない。誤って書くと、利用者に余計なスキルやフックが入る。

| 本文での使い方                                                                       | 書く場所                      |
| ------------------------------------------------------------------------------------ | ----------------------------- |
| 主な手順が、他スキルの手順・同梱ファイルの利用やフックの動作を前提にしている         | `needs_skills`・`needs_hooks` |
| 「詳しくは〜を参照」「〜の場合は別スキルを使う」、無いときの代わりの手順が本文にある | `requires_skills` のまま      |
| CLI                                                                                  | `requires_repo_tools`         |

- 書けるのは配布しているものだけ。`needs_skills` は `ai-tools.yaml` で配布するスキル 1 つに決まる名前、`needs_hooks` はフックカタログで `distributable: true` の hook id。`superpowers:...` のような外部のスキルや、配布しない `maintenance/plugin/**` のスキルには使えない。`skill/check/check_needs.py`（`just --justfile maintenance/scripts/justfile skill-needs-check`、pre-commit と CI でも走る）が検査する。
- 項目が無ければ `none` とみなす。補完も AI による判定もしない。人が本文を読んで決める。
- 循環してよい。互いに必須なら両方が入る。
- 必須をたどって 4 個以上のスキルが入るなら、書きすぎを疑って見直す。
- `requires_hooks` は概要を書く自由文で、`needs_hooks` は機械が読む hook id。両方に書いてよい。

## スクリプトの実行

リポジトリ全体を対象にする通常の実行は、`maintenance/scripts/justfile`のレシピを使う。

```bash
just --justfile maintenance/scripts/justfile skill-meta-fields-fill
```

対象を絞る、または実行前に件数だけ確認する場合は、スクリプトを直接実行する。

```bash
uv run --directory maintenance/scripts python -m skill.set.skill_meta_field_fill --dry-run maintenance/plugin/skills/<skill-name>
uv run --directory maintenance/scripts python -m skill.set.skill_meta_field_fill maintenance/plugin/skills/<skill-name>
```

スクリプトはスキルディレクトリを1回の`aim`呼び出し（`@path` + `--format json` + `--full-content-names`）に渡し、ディレクトリツリーと各ファイル内容をもとに新7フィールドを判定する。既存の空でない値は保持し、不足している値だけを`SKILL.md`へ補完する。実行には`aim`と`OPENROUTER_API_KEY`が必要である。

## レビュー観点

実行後は必ず`git diff`を確認し、次をレビューしてから次の作業へ進む。

- 変更対象が意図したスキルだけで、説明文や本文など無関係な箇所が書き換わっていない。
- 各値が対象スキルの`SKILL.md`、README、参照スクリプト、設定を根拠としている。AIが推測した依存関係をそのまま採用しない。
- `meta_field.yaml`の形式に従い、複数値はスカラーのカンマ区切り、該当なしは`none`になっている。
- 既存の`meta:`値を不必要に上書きしていない。`meta.version`以外を変更した場合も、必要なバージョン更新を確認する。
- **AI判断は誤りうるため、レビュー無しで一括コミットしない。**

## 関連

- [skill-md-commits](./skill-md-commits.md) — `SKILL.md`をコミットする際のpre-commitフックの挙動（生成物再生成・defaultsバックフィル・meta.versionバンプチェック）と落とし穴
- [aim-automation](./aim-automation.md) — このリポジトリ自身がaimを使っている例
- [repo-ssot-pattern](./repo-ssot-pattern.md) — `meta_field.yaml`というSSOTが従う設計パターン
- [skill-tool-relations](./skill-tool-relations.md) — スキル↔ツールの関係グラフと変更時の修正箇所。手順は `changing-skills-and-tools` スキル

## このドキュメントの位置づけ

`maintenance/plugin/`はこのリポジトリ自身のメンテナンス用であり、ユーザー向けプラグインではない。既存方針に従い、この内容を`ai-tools.yaml`へ登録しないこと。登録しなければマーケットプレイスおよび`skills-site`の公開対象にもならない。新しいドキュメントをこの配下に追加する場合も同様に扱う。
