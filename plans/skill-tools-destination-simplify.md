---
type: Plan
status: planning-breakdown
order: 7/7
depends_on:
  - ./skill-tools-docs-and-surface.md # 完了していること（設定の説明を docs/configuration.md へ書くため）
---

## 実装ステータス

- [ ] 配置先の解決を説明できるようにし、設定の書き方の説明を整理する

# skill-tools: 配置先の解決の簡素化 実装プラン

## やること

- `skill-tools config explain [--target t] [--global] [<skill>...]` を足す。各スキルが **どこへ入るか** と **どの設定のどの層・どのキーでそう決まったか**（組み込み既定 / グローバル設定 / プロジェクト設定 × `targets.<t>.destination` / `skills.<id>.destinations.<t>` / `skills.<id>.destination` / `global_destination` …）を出す。
- `install-skills --dry-run` の各行に、決め手になったキーを短く添える（`(from targets.agents.destination)`）。
- `skills.<id>.destination` は「旧形式」と呼ばず、「`--target` を省いたときのスキル個別の配置先」として docs で位置づけ直す。非推奨にはしない（下の決定事項）。
- 設定を読むときに、効かない組み合わせ（`--global` でしか使わないキーをプロジェクトの設定に書いた、どの target からも参照されない `skills.<id>.destinations.<t>` など）を警告する。

## 実行前のレビューで判明した変更

- 初版にあった「`skills.<id>.destination` を非推奨にして `config migrate` で `destinations.<t>` へ書き換える」はやめた。`destination_for(canonical_id, target=None)` では、target を省いたときのスキル個別の配置先を書ける手段がこのキーしかない。名前付き target の既定値が無いときの予備にも使われている。書き換えると manifest の entry の `target` が `null` から名前付きに変わり、`--target` を省いた install の行き先も変わる。

## 読むべきファイル・実行推奨Grep

**解決の順序を正確に把握するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/config/__init__.py` の `destination_for` / `global_destination_for` と、層のマージ（組み込み・グローバル・プロジェクト・`--config`）
- 読む: `tools/skill-tools/skill_tools/install/installer.py` の `resolve_install_target`
- 読む: `tools/skill-tools/docs/configuration.md`（docs-and-surface プランで分割した後）— 説明されている解決順と実装が一致しているか

**書き換えの安全性を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/cli/config_cmd.py` — `config init` / `config show` の書き方（設定ファイルを書く既存の処理）
- Grep: `destination:` をアンブレラのルートの `skill-tools.example.yaml` と `skills/`・`tools/`・`templates/` の `skill-tools.yaml*` で検索 — 設定例がどのキーを使っているか

## 触るファイル

### 変更

- `tools/skill-tools/skill_tools/config/__init__.py` — 解決の経緯（どの層・どのキー）を返す関数、効かない組み合わせの警告
- `tools/skill-tools/skill_tools/cli/config_cmd.py` — `config explain`
- `tools/skill-tools/skill_tools/cli/skills.py` — `--dry-run` の行に決め手のキー
- `tools/skill-tools/skill-tools.yaml.example` — 各キーがどの場面で効くかのコメント
- `skill-tools.example.yaml`（アンブレラのルート）— 同上
- `tools/skill-tools/pyproject.toml` — 版を上げる（minor）
- `tools/skill-tools/tests/test_config.py` / `test_cli.py`
- `tools/skill-tools/docs/configuration.md` / `README.md`
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` — `meta.version` を上げる
- Grep で見つかった旧形式を使う設定ファイル・サンプル

## 決定事項・注意点／落とし穴

| 決定                                                                        | 理由                                                                                                                                              |
| --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| 解決の順序もキーも変えない。分かりにくさは explain と docs と警告で解消する | 順序やキーを変えると、既存のプロジェクトで次の update から配置先が変わり、別の場所に二重に入る。target 省略時の個別配置先には代わりの書き方がない |
| 設定ファイルを書き換えるコマンド（migrate）は作らない                       | 書き換える先の形式がない（上記）。YAML のコメントを保てない書き換えの危険だけが残る                                                               |
| 解決の経緯は、実際の解決と同じ関数から返す（説明用に別の実装を書かない）    | 説明と実際の挙動がずれない                                                                                                                        |

- 落とし穴: `--config` / `SKILL_TOOLS_CONFIG` を使ったときは単一ファイルで層のマージをしない。explain の「層」の表示もそれに合わせる。
- 落とし穴: `--global` では `skills.<id>.destination(s)` を使わない（プロジェクト専用）。explain で「global では無視」と明示する。
- 落とし穴: manifest に記録済みの entry の配置先は、設定を変えても動かない（update は記録の install path を使う）。設定を変えて配置先が変わった場合、既存の entry はそのままで、新しく入れるものだけが新しい場所に入る。explain でこの差を `managed at <記録の場所>` として出す。

## ルール更新ポイント

- `tools/skill-tools/docs/configuration.md`: 解決順の表を explain の出力と同じ用語に揃える。`skills.<id>.destination` は「`--target` を省いたときの個別配置先」と説明し、`destinations.<t>` との使い分けを書く。
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`: 「スキルが思った場所に入らない」→ `config explain <skill>`。

## 進め方

- **実行主体**: メインのエージェント。旧形式を使う設定の洗い出しは Explore サブエージェントに任せてよい。
- **TODO化**: 「解決の経緯を返す関数＋explain」「`--dry-run` の注記・効かない組み合わせの警告」「ドキュメント・SKILL.md」の 3 項目。
