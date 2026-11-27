---
type: Plan Step
status: planning-breakdown
---

# Step 3: `sync-skills --update` / `hooks sync --update`

## やること

- `sync-skills --update`: 今の「足りないものを入れ、外れたものを消す」に加えて、管理下で一覧に残っているスキルの中身の更新（`update-skills` と同じ処理）まで行う。
- `hooks sync --update`: 同じくフックの更新まで行う。
- 設定 `sync.update: true` で `--update` を既定にできる（`--no-update` で打ち消す）。
- 処理の順は「drift と衝突の事前検査（削除・追加・更新すべて）→ 削除 → 更新 → 追加」。事前検査で 1 つでも止まる理由があれば何も変えない（今の sync と同じ方針）。
- Step2 の `--all-projects` とも組み合わせられる。

## 読むべきファイル・実行推奨Grep

**今の sync と update の処理順を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/cli/skills.py` の `_command_sync`（事前検査 → 削除 → 追加）と `_command_update`（source の一致確認・`unchanged` の判定・drift 検査）
- 読む: `tools/skill-tools/skill_tools/cli/hooks.py` の sync / update

**設定の追加を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/config/__init__.py` の `install_skills` / `hooks.install` の読み込み（`sync` キーを足す位置）

## 触るファイル

### 変更

- `tools/skill-tools/skill_tools/cli/skills.py` — sync に更新の段を足す
- `tools/skill-tools/skill_tools/cli/hooks.py` — 同上
- `tools/skill-tools/skill_tools/config/__init__.py` — `sync.update`
- `tools/skill-tools/skill-tools.yaml.example`
- `tools/skill-tools/tests/test_skills_sync.py` / `test_hooks_sync.py`
- `tools/skill-tools/docs/commands.md` / `docs/configuration.md` / `README.md`
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` — `meta.version` を上げる

## 決定事項・注意点／落とし穴

| 決定                                                                                                                               | 理由                                                                                                  |
| ---------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| 既定は今までどおり更新しない。`--update` と設定で選ぶ                                                                              | 既存の手順・スキルが「sync は中身を変えない」前提で書かれている                                       |
| 更新の段は source が設定と違う entry を飛ばして警告する（`update-skills` の選択子なしと同じ）                                      | 暗黙の source 切り替えをしない規約                                                                    |
| 削除・更新・追加を 1 つの transaction にはまとめず、今の sync と同じく段ごとに実行する。ただし事前検査はすべての段について先に行う | 今の installer の transaction の単位を変えずに済む。途中で失敗したときの状態は、各段の journal が戻す |

- 落とし穴: 更新の段で `--force` の意味が「drift を上書きする」になる。今の sync の `--force` は「消すスキルの drift」にだけ効く。意味が広がることを docs に明記する。
- 落とし穴: 設定のトップレベルの未知のキーは `ConfigError` になる。`sync.update` をプロジェクトの `skill-tools.yaml` に書くと、旧版の skill-tools ではそのプロジェクトで全コマンドが止まる。`docs/configuration.md` の「この版で足したキーと、旧版での扱い」に追記する。
- 落とし穴: lockfile（skill-versioning プランの Step2）を使っている場合、sync の最後に lockfile を 1 回だけ書き直す（段ごとに書き直さない）。

## ルール更新ポイント

- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`: 「設定どおりに全部揃えたい」→ `sync-skills --update`（全プロジェクトなら `--all-projects` も）。sync と update の使い分けの記述を更新する。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「skills の `--update`」「hooks の `--update`」「設定・ドキュメント・SKILL.md」の 3 項目。
