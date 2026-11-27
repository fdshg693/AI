---
type: Plan
status: planning-breakdown
order: 5/7
depends_on:
  - ../skill-tools-docs-and-surface.md # 完了していること（説明を docs/ の分割先へ書くため）
  - ../skill-tools-project-registry/00-overview.md # 全ステップ完了していること（adopt がイベントを記録し、--all-projects が台帳を使う）
blocks:
  - ../skill-tools-install-report.md # 本プラン完了後に着手可（集計に管理外のコピーも数えるため）
---

## 実装ステータス

- [ ] [01-scan-unmanaged.md](01-scan-unmanaged.md) — 配置先にある管理外のスキルを見つけ、カタログのどのスキルかを突き合わせる
- [ ] [02-adopt.md](02-adopt.md) — `adopt`: カタログと同じ中身の管理外スキルを manifest の管理下に入れる

# skill-tools: 管理外スキルの検出と取り込み 実装プラン - 概要

## 要件

- プロジェクトと `--global` の配置先にある、manifest に無いスキル（手でコピーしたもの・旧版の skill-tools で入れたもの）を一覧できる。
- 見つけたスキルが、カタログのどのスキルの、変更なしのコピーか・変更したコピーか・カタログに無いものかを示す。
- 変更なしのコピーは、入れ直さずにそのまま管理下へ入れられる。

## 実装ステップ

1. [01-scan-unmanaged.md](01-scan-unmanaged.md) — 検出と突き合わせ（読むだけ）
2. [02-adopt.md](02-adopt.md) — 管理下への取り込み

## 主要な決定事項

| 決定                                                                                 | 理由                                                                                   |
| ------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------- |
| 探す場所は、設定で解決される配置先（targets・global_destination を含む）だけ         | 配置先の外にあるスキルはエージェントも読まない。走査範囲を広げると遅く、誤検出が増える |
| 突き合わせはスキル名で候補を絞り、バンドルの hash で「同一」か「変更あり」かを決める | 名前だけでは別物の同名スキルを同一とみなしてしまう                                     |
| プラグイン経由で入ったスキル（`~/.claude/plugins/` など）は対象外                    | skill-tools の管理対象ではなく、エージェントごとに場所と形式が違う                     |
| 取り込めるのは「同一」のものだけ。変更ありは `install-skills --overwrite` を案内する | 変更ありのものを取り込むと、最初から drift した entry ができる                         |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `tools/skill-tools/skill_tools/install/unmanaged.py`
- `tools/skill-tools/tests/test_unmanaged.py` / `test_adopt.py`

### 変更

- `tools/skill-tools/skill_tools/cli/skills.py` / `cli/__init__.py`
- `tools/skill-tools/skill_tools/install/manifest.py`
- `tools/skill-tools/README.md` / `docs/commands.md`
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`
- `maintenance/docs/skill-tools-contract.md`

## ルール更新ポイント

- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`（Step2）: 「手で置いたスキルを管理下にしたい」→ `installed-skills --unmanaged` で確認して `adopt`。`meta.version` を上げる。
- `maintenance/docs/skill-tools-contract.md`（Step2）: コマンドの表に `adopt`。

## 進め方

- **TODO化**: ステップ一覧の各項目をそのまま 1 つの TODO にする。各ステップの実行主体・TODO 粒度は各ステップファイルの「進め方」節を参照。
