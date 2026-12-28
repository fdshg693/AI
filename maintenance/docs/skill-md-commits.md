---
type: Repo Convention
title: SKILL.md変更のコミット手順とpre-commitフックの挙動
description: Explains what this repository's lefthook pre-commit hook does whenever a commit touches any SKILL.md (regenerating skill-catalog.json/CATALOG.md, backfilling meta.version/meta.description defaults, blocking on a missing meta.version bump), and how to get such a commit through cleanly. Use when a commit touching SKILL.md files fails in lefthook, when the pre-commit hook produces a much larger diff than expected, or when asked how to bump meta.version across many skills at once.
tags: [repo-wide]
generated: { by: reference_agent/cline-glm-5.2, at: 2026-08-09T14:39:30Z }
status: stable
---

# SKILL.md変更のコミット手順とpre-commitフックの挙動

`**/SKILL.md`にマッチするファイルをステージしてコミットすると、`lefthook.yml`の`pre-commit`フックが複数のステップを自動実行する。挙動を知らずにコミットすると、想定より大きい差分が生まれたり、コミット自体が失敗したりする。このドキュメントはその挙動と対処法をまとめる。エージェントがコミットするときは生の`git commit`ではなく[committing](../plugin/skills/committing/SKILL.md)のラッパーを使い、lefthook生ログではなく成功/失敗ジョブと直し方だけを読む。

## pre-commitフックが自動でやること

`experiments/` 内の作業用コピーは、スキルの検索・メタデータ補完・バンプ検査と Markdown 自動整形の対象外。原本の更新には、原本を所有するリポジトリで以下の手順を使う。

目印のファイル `.chat-skills` を置いたフォルダ（`chat-skills/skills/`・`chat-skills/probes/`）の `SKILL.md` も、検索・メタデータ補完・バンプ検査の対象外。チャットアプリへそのままアップロードするので、このリポジトリ独自の `meta:` を足さない。

`SKILL.md`をステージした状態で`git commit`すると、次が順に走る（`lefthook.yml`参照）。

1. **生成物の再生成**（`stage_fixed: true`。ただし再ステージされるのは元からステージ済みだったファイルだけ）
   - 各プラグインの `CATALOG.md` は、それを持つリポジトリのコミットで書き換わり、同じコミットに入る。手でステージしない
   - `skill-catalog.json` などの集約生成物はアンブレラのコミット（ポインタ更新）でだけ作る（詳細は[ai-tools-config](./ai-tools-config.md)、[lefthook-automation](./lefthook-automation.md#コミット元の境界)）
   - `skills/plugins/ai-tools-knowledge/**` が対象なら、gitignore 済みのワークスペースコピー（`.cline/skills/` 等）も作り直す（コミットには入らない）
2. **meta.version / meta.description / meta.tag のデフォルト値バックフィル**（`stage_fixed: true`）
   - コミット元のリポジトリでステージ済みの`SKILL.md`だけについて、値が空のフィールドに`1.0.0`/`no description`/`[]`を補完する。ステージしていないスキルや他のリポジトリのスキルは書き換えない。リポジトリ全体を補完したいときは`just skill-versions` / `just skill-descriptions` / `just skill-tags`を手で実行する（`--all`相当）。
   - パス指定コミット（`git commit -- <path>`）で補完が要るときは、何も書かずに止まる。ステージしてパスを付けずにコミットする。
3. **meta.versionバンプチェック（ブロッキング、自動修正なし）**
   - `skill/check/check_skill_version_bump.py`が、ステージ済みの各`SKILL.md`をHEADと比較し、「`meta.version`以外の内容が変わったのに`meta.version`が変わっていない」ファイルがあればコミットを拒否する。
4. **`CHANGELOG.md`の検査（ブロッキング、自動修正なし）**
   - `skill/check/check_skill_changelog.py`が、`CHANGELOG.md`を持つスキルについて、見出しの形・日付・順番・重複と、`meta.version`との関係を見る。`CHANGELOG.md`だけ、`SKILL.md`だけのコミットでも走る。どちらも index から読むので、ステージしていない修正は数えない。

## meta.versionバンプで止まったときの直し方

```bash
just --justfile maintenance/scripts/justfile skill-version-bump
```

引数なしで実行すると、`check_skill_version_bump.py`が拒否する対象（ステージ済みで未バンプのファイル）を自動検出して一括バンプする（末尾の数値セグメントのみ+1、`1.2.3-beta`のような接尾辞は落として`1.2.4`にする。`maintenance/scripts/skill/set/bump_skill_versions.py`参照）。特定ファイルだけバンプしたい場合はパスを直接渡す。

手でバンプしてもよい（`meta.version`を1つ上げるだけ）。

## CHANGELOG.mdの検査で止まったときの直し方

`文書:行: 理由`の行を直してステージする。書く基準と形は[skill-tools-contract](./skill-tools-contract.md)の10節。

| 理由                          | 直し方                                                                                                                     |
| ----------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `is not in the form`          | 見出しを`## X.Y.Z - YYYY-MM-DD`にする。`Unreleased`や版の前の`v`は使えない。版でない`##`の節は置かない                     |
| `the date ... does not exist` | 実在する日付にする                                                                                                         |
| `put the newest first`        | 新しい版を上に並べ替える                                                                                                   |
| `is also listed on line`      | 同じ版の見出しを1つにまとめる                                                                                              |
| `is newer than meta.version`  | `SKILL.md`の`meta.version`をその版まで上げてステージする（上げてあればステージし忘れ）。見出しの版が間違いなら見出しを直す |
| `meta.version is ...`         | `meta.version`を`X.Y.Z`の形にする（`-beta`などを付けない）                                                                 |

`meta.version`の版の見出しが無いことはエラーにならない。使う側の対応や判断が変わる変更なら、書き忘れていないかを自分で確かめる。

全リポジトリのスキルを調べるには`just --justfile maintenance/scripts/justfile skill-changelog-check`。

## 往復を減らすための事前実行

多数の`SKILL.md`を一度に触るコミットでは、`git commit`を叩く前に次を手動実行しておくと、pre-commitフックでの失敗→修正→再コミットの往復を減らせる。

```bash
just --justfile maintenance/scripts/justfile skill-versions
just --justfile maintenance/scripts/justfile skill-descriptions
just --justfile maintenance/scripts/justfile skill-tags
just --justfile maintenance/scripts/justfile skill-catalog
just --justfile maintenance/scripts/justfile skills-catalog-md
just --justfile maintenance/scripts/justfile skill-version-bump
git add -A
git status   # 差分の全体像を確認してからコミットする
git commit -m "..."
```

## 落とし穴

- **`find_skill_md_files`（`maintenance/scripts/skill/util/skill_frontmatter.py`）はvendor/buildディレクトリを除外している**（`node_modules` / `.venv` / `venv` / `.git` / `__pycache__` / `dist` / `.astro` / `generated`）。新しいビルド出力ディレクトリ配下に`SKILL.md`のコピーが生成されるようになった場合（新しい静的サイトのビルド先など）、`skill-versions`/`skill-descriptions`実行時に`PermissionError`等でクラッシュすることがある。原因を都度追わず、まず`EXCLUDED_DIRECTORY_NAMES`に該当ディレクトリ名を追加する。
- **失敗したコミットでもファイルへの書き込みは残る**ことがある（バックフィルまでは成功し、後段のバンプチェックだけ失敗する等）。再コミットする前に必ず`git status`を再確認し、`git add`をやり直す。

## 関連

- [ai-tools-config](./ai-tools-config.md) — マーケットプレイス・スキルカタログ生成の詳細
- [skill-meta-fields](./skill-meta-fields.md) — `meta:`ブロックの新7フィールド運用
- `.claude/rules/skill-meta-fields.md` — `meta.version`SSOT・バンプ運用のルール本文
- [committing](../plugin/skills/committing/SKILL.md) — このリポジトリ全体のコミット手順（ステージ対象・件名・フック失敗時）

## このドキュメントの位置づけ

`maintenance/plugin/`はこのリポジトリ自身のメンテナンス用であり、ユーザー向けプラグインではない。既存方針に従い、この内容を`ai-tools.yaml`へ登録しないこと。
