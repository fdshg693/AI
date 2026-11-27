---
type: Plan Step
status: implementing-done
---

# Step 1: 管理外スキルの検出と突き合わせ

## やること

`installed-skills --unmanaged [--project-dir P | --global | --all-projects] [--json] [--offline]` を足す。

- スコープの配置先（既定の `.claude/skills`、`targets` の各 destination、スキル個別の destination、global では `global_destination` の解決結果）の直下で、`SKILL.md` を含み manifest に記録されていないディレクトリを列挙する。
- 各ディレクトリについて、SKILL.md の `name` と同じ名前のスキルをカタログから探し、バンドルの hash を比べて `identical`（カタログ X と同一）/ `modified`（カタログ X の変更されたコピー）/ `unknown`（カタログに無い）を出す。
- `--offline` は source を読まず、名前と場所だけを出す。
- `--all-projects` は台帳のスコープを回る（project-registry プランの台帳を使う）。
- `--unmanaged` を付けないときの `installed-skills` の挙動（source・設定を読まず manifest だけを一覧する）は変えない。`--unmanaged` のときだけ設定と source を読むので、`_add_runtime_arguments` 相当の引数（`--config`・`--source` など）を `installed-skills` に足す。

## 読むべきファイル・実行推奨Grep

**配置先の解決と既存の重複警告を再利用するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/cli/skills.py` の `_warn_about_global_duplicates` — 「manifest に無いが `~/.claude/skills` に同名で SKILL.md があるディレクトリ」を見つける既存の処理。同じ探し方を一般化する
- 読む: `tools/skill-tools/skill_tools/config/__init__.py` の `destination_for` / `global_destination_for` と `targets` — 配置先の候補の全列挙の仕方
- 読む: `tools/skill-tools/skill_tools/install/manifest.py` の `bundle_file_hashes` — カタログ側のバンドル hash

**ハッシュの取り方を揃えるため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/install/policy.py` — バンドルコピーの除外/包含ポリシー。配置先のディレクトリを hash するときも同じ除外（`.venv/`・`__pycache__/` など）を効かせないと、実行後に生じたファイルで `modified` になる
- 読む: `tools/skill-tools/skill_tools/install/installer.py` の `_tree_hashes`

## 触るファイル

### 新規

- `tools/skill-tools/skill_tools/install/unmanaged.py` — 配置先の列挙・管理外ディレクトリの検出・カタログとの突き合わせ
- `tools/skill-tools/tests/test_unmanaged.py`

### 変更

- `tools/skill-tools/skill_tools/cli/skills.py` — `installed-skills --unmanaged`、既存の重複警告を `unmanaged.py` の関数に置き換え（挙動は変えない）
- `tools/skill-tools/docs/commands.md`

## 決定事項・注意点／落とし穴

| 決定                                                                                                                               | 理由                                                                          |
| ---------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| 配置先のディレクトリの hash は、manifest に記録するときと同じ相対パス・同じ除外で取る                                              | `adopt` で記録する hash と、`update-skills` の drift 検査の hash を一致させる |
| リンク（Junction・symlink）の配置は、ストアを指していれば「manifest 漏れのリンク」として別扱いで出し、それ以外のリンク先は辿らない | ストアの外を指すリンクは利用者の意図的な構成で、中身を読む理由がない          |
| SKILL.md の frontmatter が読めないディレクトリは `unknown (invalid SKILL.md)` として出し、全体を止めない                           | カタログの検証とは違い、利用者の手元のファイルの不備で一覧を止めない          |

- 落とし穴: 同名のスキルがカタログに複数ある（プラグインをまたいで名前が重なる）と候補が複数になる。全候補と hash を比べ、一致したものを採用し、どれとも一致しなければ候補をすべて出す。

## 実行中に判明した変更

- `--all-projects` は既存の `_run_all_projects`（スコープごとに見出しを出す）を使わず、`status` と同じく 1 つの表・1 つの JSON（`{"scopes": [...]}`）にまとめた。単一スコープの `--json` も同じ形。manifest の無い台帳スコープも調べる（manifest が消えても配置先のスキルは残るため）。
- ストアの外を指すリンクは「辿らない」だけでなく一覧にも出さない（アンブレラの `tools/.claude/skills/` のような Junction の構成を毎回 noise として出さないため）。`--offline` の状態名は `unchecked`。
- `--unmanaged` 無しで `--offline` / `--all-projects` / `--config` などを付けたら終了コード `2`（黙って無視しない）。`--check-lock` とは併用不可。
- Step2 向け: `skill_tools/install/unmanaged.py` の `find_unmanaged` → `classify` が返す `UnmanagedSkill.canonical_id`（`identical` のときだけ値がある）と `found.install_path` / `found.destination` を `adopt` がそのまま使える。記録する hash はカタログ側の `bundle_file_hashes`（`identical` なのでディスクと一致）。

## ルール更新ポイント

なし（Step2 でまとめて書く）。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「配置先の列挙と検出」「カタログとの突き合わせ・CLI」の 2 項目。
