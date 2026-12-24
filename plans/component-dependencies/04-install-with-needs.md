---
type: Plan Step
---

# Step 4: `skills install` が必須の部品も入れる

## やること

- **`skills install`**: 必須のスキルとフックを同じ範囲（プロジェクトか `--global`）に入れ、`needed by <名前>` と表示する。`--dry-run` でも同じ内容を出す。`--no-deps` なら入れずに不足を知らせる。
- **再実行で直す**: 指定したスキルが導入済みで必須が欠けているときは、スキルに触れず、欠けたものだけを入れる。欠けが無ければ今までどおり `already exists` で止まる。
- **関連の案内**: `requires_skills` のうち入っていないものを、`related:` として 1 行で出す。
- **逆向きの案内**: `hooks install` は、そのフックを使うスキルが入っていなければ名前と導入コマンドを出す。`tools install` は、そのツールを使うスキルの名前を出す（範囲の指定が無いコマンドなので、入っているかは調べない）。

## 読むべきファイル・実行推奨Grep

**既存の流れに組み込むため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/cli/skills_install.py`（計画と書き込みの分かれ目）、`install/plan.py`（`already exists` の判定）
- 読む: `tools/skill-tools/skill_tools/hooks/install.py`（`select_install_targets`・`apply_hook_changes`・`global_agents`）、`cli/hooks.py`・`cli/tools_cmd.py`

**二重に警告しないため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/cli/doctor_cmd.py` の `_warn_missing_setup`

## 触るファイル

### 変更

- `tools/skill-tools/skill_tools/cli/{skills_install,hooks,tools_cmd,arguments}.py`・`cli/__init__.py`・`install/plan.py`・`needs/`
- `tools/skill-tools/tests/` — `test_cli_skills.py`・`test_install_scope.py`・`test_link_install_cli.py`・`test_hooks_install.py`・`test_cli_tools.py`・`test_needs.py`
- `tools/skill-tools/` の `README.md`・`docs/{needs,hooks,safety}.md`・`CHANGELOG.md`・`pyproject.toml`、スキル `skill-tools-cli`
- `skill-tools.example.yaml`、`maintenance/docs/skill-tools-contract.md`

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                       | 理由                                                                                                                                     |
| ------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------- |
| 計算と検査を全部終えてから、スキル → フックの順に書く                                                                                      | 別々の transaction なので全体は 1 つにできない。途中で止まっても、上の再実行で残りが入る                                                 |
| 既に入っている部品は更新も上書きもしない                                                                                                   | 依存を理由に、手元の変更や版を変えない。`--overwrite` は指定したスキルだけに効かせる                                                     |
| 登録先のエージェントは Step 3 の対応で決める。`skills install --agent` で上書きできる。決まらなければ、書き込む前に終了コード `2` で止める | 推測で別のエージェントの設定を書き換えない。設定が無いときの既定（`.claude/skills`）は `claude` に決まるので、今動くコマンドは止まらない |
| 対応しないエージェント・`--global` に対応しないエージェントでは、警告して続ける                                                            | スキル自体は置ける                                                                                                                       |
| 名前が source に無い必須は、警告して続ける                                                                                                 | 1 件の誤りで導入全体を止めない                                                                                                           |

- フックカタログは、必須のフックがあるときだけ読む。逆向きの案内のための読み取りは、失敗したら省く。
- 利用記録では、依存で入ったものも普通の `install` として数える。収集 API の形を変えないため。

## ルール更新ポイント

- `maintenance/docs/skill-tools-contract.md` の「`SKILL.md` frontmatter」にある `needs_*` の記載（Step 3 で追加済み）に、`skills install` が入れることを足す。

## 作業単位

- [x] `skills install`（必須のスキル・フック、再実行、`--no-deps`、関連の案内）
- [x] `hooks install`・`tools install` の案内
- [x] アンブレラ: 例・契約の文書・ポインタの更新

## 進め方

- **実行主体**: メイン。
- 検証: 設定の無い一時フォルダで `skills install task-tracker` を実行し、フックが `.claude/settings.json` に登録される。フックだけを消すと `status --exit-code` が `5` になり、再実行で直る。`--global`・`--mode link`・`--no-deps` もテストする。

## 計画との差分

- `hooks install` の逆向きの案内は、local source のときだけ出す。GitHub ではスキルの数だけ API を呼び、認証なしの上限に当たるため。
- `related:` に出すのは source にあるスキルだけ。`superpowers:...` のような外部のスキルは、案内しても入れられないため。
- 指定したスキルに未導入のものが混ざるときも、導入済みのどれかで必須が欠けていれば続ける（導入済みは触らず、未導入と欠けたものを入れる）。
- 既に管理しているスキルの必須もたどる。`status` が直接の必須しか出さなくても、1 回の再実行で全部そろう。
- `--overwrite` を指定したスキルだけに効かせるため、上書きの可否を導入計画の 1 件ごとに見るようにした（`install/plan.py` の `check_plan`）。
- `wanted_with_needs` は target とフックを扱わないので使わず、`needs/install.py` を作った。CLI 側は `cli/needs_install.py`。Step 5 の `templates install` は、この 2 つを使える。
- 必須のフックの配置先に管理外の同名ファイルがあるときは、スキルも入れずに止める。
- テストは `test_needs.py` にまとめた。
