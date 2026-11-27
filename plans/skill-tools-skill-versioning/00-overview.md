---
type: Plan
status: planning-breakdown
order: 3/7
depends_on:
  - ../skill-tools-docs-and-surface.md # 完了していること（説明を docs/ の分割先へ書くため）
blocks:
  - ../skill-tools-fleet-ops/00-overview.md # 本プラン完了後に着手可（status が版の差を表示し、sync が lockfile を書き直すため）
---

## 実装ステータス

- [ ] [01-version-in-manifest.md](01-version-in-manifest.md) — `meta.version` をカタログで読み、manifest に記録して update で表示する
- [ ] [02-lockfile.md](02-lockfile.md) — コミットできる lockfile `skill-tools.lock` と `sync-skills --locked`

# skill-tools: スキルの版と lockfile 実装プラン - 概要

## 要件

- SKILL.md の `meta.version` を、入れた時点の版として manifest に記録する。`update-skills` は「1.2.0 → 1.3.0」のように版の変化を表示する。
- 「入れたいスキル」（`skill-tools.yaml` の `install_skills`）と「実際に入れた版」を、マシン固有の情報を含まない lockfile に書き出し、コミットできるようにする。
- clone した先で、lockfile どおりに入っていることを確かめる（違えば止まる）手段を用意する。

## 実装ステップ

1. [01-version-in-manifest.md](01-version-in-manifest.md) — カタログ・manifest（schema v4）・update の表示
2. [02-lockfile.md](02-lockfile.md) — lockfile の生成・検証

## 主要な決定事項

| 決定                                                                                             | 理由                                                                                                                                                   |
| ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 版の正本は SKILL.md の `meta.version`。無いスキルは版なし（`null`）として扱い、hash だけで比べる | このリポジトリでは `meta.version` の更新が pre-commit で強制されている（`check_skill_version_bump.py`）。他の source では無いこともある                |
| 更新の要否は今までどおりファイルの hash で決め、版は表示と lockfile の記録にだけ使う             | 版を上げ忘れた変更も拾える。版を基準にすると、版が同じで中身が違うときに更新が漏れる                                                                   |
| manifest は schema v4 に上げる                                                                   | entry の未知のキーを検証でエラーにしている（`_validate_entry`）。旧版の skill-tools は v4 を「unsupported」として変更を拒否する（v3 のときと同じ移行） |
| lockfile は manifest とは別ファイルにし、manifest はコミットしない前提を変えない                 | manifest は絶対パス（外部の local source）や target の解決結果を含みマシンに依存する。共有したいのは「どのスキルをどの版で」だけ                       |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `tools/skill-tools/skill_tools/install/lockfile.py`
- `tools/skill-tools/tests/test_lockfile.py`
- `tools/skill-tools/docs/lockfile.md`

### 変更

- `tools/skill-tools/skill_tools/models.py`
- `tools/skill-tools/skill_tools/catalog/__init__.py`
- `tools/skill-tools/skill_tools/install/manifest.py`
- `tools/skill-tools/skill_tools/cli/skills.py`
- `tools/skill-tools/tests/test_manifest.py` / `test_cli.py` / `test_skills_sync.py` / `test_source_catalog.py`
- `tools/skill-tools/README.md` / `docs/commands.md` / `docs/safety.md`
- `tools/skill-tools/pyproject.toml`（版を上げる）
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`
- `maintenance/docs/skill-tools-contract.md`

## ルール更新ポイント

- `maintenance/docs/skill-tools-contract.md`（Step1）: 入力契約の「SKILL.md frontmatter」に、`meta.version` を skill-tools が版として読むこと（文字列であること、無くてもよいこと）を追記。
- `tools/skill-tools/docs/safety.md`（Step1）: manifest schema v4 と、旧版 skill-tools が v4 を拒否する移行の注意。
- `tools/skill-tools/docs/lockfile.md`（Step2, 新規）: lockfile の中身・コミットの推奨・`--locked` の挙動。

## 進め方

- **TODO化**: ステップ一覧の各項目をそのまま 1 つの TODO にする。各ステップの実行主体・TODO 粒度は各ステップファイルの「進め方」節を参照。
