---
type: Plan
status: ready
steps: # 上から実行順。互いに独立しているので、着手できないものは飛ばしてよい
  01-agentflow-connectors: todo
  02-skill-tools: todo
  03-pyinspect-azspeech: todo
  04-mcps: todo
  05-writing-skill-web: todo
  99-wrap-up: todo
---

# 自動リファクタの途中で見つかった不具合の修正 実装プラン - 概要

## 要件

- 自動リファクタの試用中に見つかり、振る舞いを変えないために残した不具合を直す。
- agentflow の claude コアで動く無人のエージェントに、claude.ai のコネクタ（Gmail・Calendar・Docs）のツールを見せない。
- 直した不具合ごとに、直す前のコードで落ちるテストを付ける。

元の一覧: [rough/01-initial-idea.md](rough/01-initial-idea.md)

## 実装ステップ

1. [01-agentflow-connectors.md](01-agentflow-connectors.md) — claude コアでコネクタを常に外し、自動リファクタ側の個別対応を消す
2. [02-skill-tools.md](02-skill-tools.md) — 設定・`needs`・`status` の 3 件と、`status` のフック判定のテスト
3. [03-pyinspect-azspeech.md](03-pyinspect-azspeech.md) — Ctrl-C の後始末と、UTF-8 でない入力の扱い
4. [04-mcps.md](04-mcps.md) — `dynamic_prompt` の採点と移行、`memo` の `.env` と検索
5. [05-writing-skill-web.md](05-writing-skill-web.md) — `]` を含むタイトルが落ちる不具合
6. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

## 主要な決定事項

| 決定                                                                                  | 理由                                                                                                                                                                                                 |
| ------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| コネクタはコアで常に外し、有効に戻す設定キーは作らない（2026-12-26 ユーザー決定）     | 使っているワークフローが無い。要るときに足せばよい                                                                                                                                                   |
| `migrate_to_firestore.py` は消さずに直す（2026-12-26 ユーザー決定）                   | まだ使う                                                                                                                                                                                             |
| 任意の改善は、`skill-tools` の `status` のテストだけ入れる（2026-12-26 ユーザー決定） | 直す不具合と同じ場所にある。残りは不具合ではない                                                                                                                                                     |
| `writing-skill-web` のセクション境界の判定は変えない                                  | `Source:` 行を持つ手元の `llms-full.txt` 3 つ（claude-code 225、cline 115、openrouter 388 区切り）で、厳しい判定と緩い判定の結果が完全に一致した（2026-12-26）。どちらかに寄せる根拠になる実物が無い |
| 1 つの不具合を 1 コミットにし、ステップごとにアンブレラのポインタを更新する           | 単独で戻せる                                                                                                                                                                                         |
| `skill-tools-1-0` との間に `depends_on` は付けない                                    | どちらも相手を待たずに進められる。ただし 1.0.0 には新しい挙動を入れない決まりなので、Step 2 は 1.0.0 より前に済ませる。挙動を変えた版からの 2 週間の待ちも数え直しになるため、早いほどよい           |

## 変更/新規ファイル一覧

### 新規

なし。

### 変更

- `workflow/agentflow/src/agentflow/cores/claude/`（`core.py`・`test_claude_core.py`・`AGENTS.md`）
- `workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/`（`agents.py`・`tests/test_loop_parts.py`・`tests/test_campaign.py`・`AGENTS.md`）
- `tools/skill-tools/`（`skill_tools/locations.py`・`skill_tools/needs/__init__.py`・`skill_tools/cli/status_cmd.py`・テスト 3 つ・`pyproject.toml`・`CHANGELOG.md`）
- `tools/pyinspect/`（`pyinspect_core/inspect.py`・`tests/test_inspect.py`）
- `tools/azspeech/`（`azspeech_cli.py`・`azspeech_core/config.py`・`tests/test_cli.py`・`tests/test_config.py`）
- `mcps/dynamic_prompt/`（採点の 2 実装と Protocol、移行スクリプト、テスト 2 つ、`docs/SCHEMA.md`・`TOOLS.md`）
- `mcps/memo/`（`infra/database.py`・`repository/memo.py`・テスト・文書）
- `skills/plugins/cc-knowledge/skills/writing-skill-web/`（スクリプト 3 つ・テスト 3 つ・`SKILL.md`）
- `skills/plugins/topics/skills/litellm-docs/`（`select_url_index.py`・`SKILL.md`）

## ルール更新ポイント

- `workflow/agentflow/src/agentflow/cores/claude/AGENTS.md` の「挙動」（Step 1）: コネクタを常に外すこと
- `workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/AGENTS.md`（Step 1）: `without_connectors()` で包む規則を削除
- `mcps/memo/docs/FOLDER_STRUCTURE.md`（Step 4）: `.env` を読み込む場所の一覧

## 進め方

- **実行主体**: メインエージェントが `steps` の順に進める。安全に関わる Step 1 を先にする。着手できないときは止まらず、次のステップへ進む。
- コミットは [committing](../../maintenance/plugin/skills/committing/SKILL.md) スキルの 2 段階の手順で行う。ほかのエージェントも同じツリーで作業しているので、着手前とコミット前に、対象のサブモジュールで `git status` を見る。自分のものでない変更は、ステージも退避もしない。
