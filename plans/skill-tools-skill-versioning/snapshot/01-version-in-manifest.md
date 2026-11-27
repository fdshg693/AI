---
type: Plan Step
status: planning-breakdown
---

# Step 1: `meta.version` をカタログで読み、manifest に記録する

## やること

- カタログ化のときに SKILL.md の `meta.version` を読み、スキルの記録（`SkillRecord` または `SkillBundle`）に持たせる。
- manifest の skill entry に任意の `version` を足し、schema を v4 に上げる（v1〜v3 は読めて、次の書き込みで v4 になる）。
- `install-skills` / `update-skills` / `sync-skills` の出力に版を出す（`installed alpha 1.2.0`、`updated alpha 1.2.0 -> 1.3.0`、版が同じで中身が違えば `updated alpha 1.2.0 (content changed, version not bumped)`）。
- `installed-skills` の TSV の末尾に `version` 列を足す（既存の列位置は変えない）。`--json` は entry の `version` をそのまま出す。
- リンク方式は、ストアの entry の manifest にも版を記録し、プロジェクトの entry にも同じ値を持たせる。

## 読むべきファイル・実行推奨Grep

**版を読む場所と持たせる型を決めるため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/catalog/__init__.py` の frontmatter 検証（`meta.status` を読んでいる箇所）— 同じ場所で `meta.version` を読む
- 読む: `tools/skill-tools/skill_tools/models.py` の `SkillBundle` / `SkillRecord` — どちらに持たせるか（installer は `SkillBundle` しか受け取っていない箇所がある）
- 読む: `tools/skill-tools/skill_tools/install/manifest.py` の `_validate_entry` / `make_entry` / `make_link_entry` / `validate_manifest` / `MANIFEST_SCHEMA_VERSION`

**表示を変える場所を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/cli/skills.py` の `_command_update` / `_unchanged` / `_command_installed`
- 読む: `tools/skill-tools/skill_tools/install/store.py` の `ensure` — ストアの entry を作る箇所
- Grep: `schemaVersion` — schema v3 を前提にしたテストと journal の検証（journal の schema は変えない）

## 触るファイル

### 変更

- `tools/skill-tools/skill_tools/models.py` — スキルの版のフィールド
- `tools/skill-tools/skill_tools/catalog/__init__.py` — `meta.version` を読む
- `tools/skill-tools/skill_tools/install/manifest.py` — `version` の検証と書き込み、schema v4
- `tools/skill-tools/skill_tools/install/store.py` — ストアの entry に版を記録
- `tools/skill-tools/skill_tools/cli/skills.py` — install / update / sync / installed の表示
- `tools/skill-tools/tests/test_manifest.py`・`test_source_catalog.py`・`test_cli.py`・`test_link_install.py`
- `tools/skill-tools/docs/safety.md` — manifest schema v4
- `tools/skill-tools/docs/commands.md` — 出力の変化と `installed-skills` の列
- `tools/skill-tools/pyproject.toml` — skill-tools の版を上げる（manifest の schema を変えるので minor）
- `maintenance/docs/skill-tools-contract.md` — 入力契約に `meta.version`

## 決定事項・注意点／落とし穴

| 決定                                                                                                         | 理由                                                                                |
| ------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------- |
| `meta.version` が文字列でない・空なら版なしとして扱い、カタログ全体をエラーにしない                          | 現状 frontmatter の不備はリポジトリ全体の利用を止める。表示用の値でそれを増やさない |
| 版の比較はしない（大小・semver の解釈をしない）。表示は「前の値 -> 新しい値」だけ                            | 版の書式は source 次第。表示に大小は要らない                                        |
| 既存の manifest の entry（版なし）は、次の `update-skills` で中身が同じなら `unchanged` のまま版だけ書き足す | 版を埋めるためだけに `--force` を求めない                                           |

- 落とし穴: 「中身が同じなら書き換えない」（`unchanged`）の判定が、版を書き足すための manifest の書き込みと混ざらないようにする。ファイルは触らず manifest だけ更新する経路が要る。
- 落とし穴: v4 の manifest は、0.8.x 以前の skill-tools では変更だけでなく読むことも拒否される（`validate_manifest` が unsupported で止まるので、`installed-skills` も動かない）。`docs/safety.md` にこの点を書く。fleet-ops の `update-skills --all-projects` と組み合わせると、1 回のコマンドで全プロジェクトの manifest が v4 になることも書く。

## ルール更新ポイント

- `maintenance/docs/skill-tools-contract.md`: 「SKILL.md frontmatter」の検証項目に「`meta.version` は版として表示・記録に使う。無い・文字列でないときは版なし」を追記。
- `tools/skill-tools/docs/safety.md`: manifest schema v4。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「カタログ・型」「manifest v4・ストア」「CLI の表示」の 3 項目。
