---
type: Plan
status: implementing-done
order: 6/7
depends_on:
  - ./skill-tools-project-registry/00-overview.md # 全ステップ完了していること（台帳とイベント記録を読む）
  - ./skill-tools-unmanaged-discovery/00-overview.md # Step1 まで完了していること（管理外のコピーも数える）
---

## 実装ステータス

- [x] `report` コマンド: スキルごとのインストール数を人気・有効性のラフな指標として集計する

# skill-tools: インストール数の集計 実装プラン

## やること

`skill-tools report [--json] [--kind skill|hook] [--since YYYY-MM-DD] [--sort current|total|name] [--offline]` を足す。スキル（`--kind hook` ならフック）ごとに次の数を出す。

- **現在の導入数**: 台帳の全スコープの manifest を読み、そのスキルを管理しているスコープの数（project と global を分けて出す）。
- **管理外のコピー数**: unmanaged-discovery の判定で `identical` / `modified` になった、そのスキルの管理外コピーの数（`--offline` では数えない）。
- **累計インストール回数・累計削除回数・更新回数**: `events.jsonl` のスコープ `project` / `global` の `install` / `remove` / `update` の件数（`reinstall`・`adopt`・スコープ `store` のイベントは数えない。記録の規則は project-registry プランの Step2）。`--since` で期間を絞る。
- **未導入**: カタログにあって一度もインストールされていないスキルも 0 件として出す（`--offline` では出さない）。

あわせて `list-skills --with-counts` で、一覧に「現在の導入数」の列を足せるようにする（`search` の並び順は変えない）。

実際にスキルが呼ばれたかは見ない（呼び出しのトラッキングはしない）。

## 読むべきファイル・実行推奨Grep

**集計の材料の読み方を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/projects/ledger.py` / `events.py`（project-registry プランで作る）— スコープの列挙とイベントの読み出し
- 読む: `tools/skill-tools/skill_tools/install/unmanaged.py`（unmanaged-discovery プランで作る）— 管理外コピーの判定
- 読む: `tools/skill-tools/skill_tools/projects/fleet.py`（fleet-ops プランで作る。まだ無ければ台帳を直接回る）— source を識別子ごとに使い回す処理

**出力の形を揃えるため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/cli/skills.py` の `_command_list` — `list-skills` の TSV / JSON の列（`--with-counts` で末尾に足す）
- 読む: `tools/skill-tools/skill_tools/cli/store_cmd.py` — `store list` の表の出し方

## 触るファイル

### 新規

- `tools/skill-tools/skill_tools/projects/report.py` — 集計
- `tools/skill-tools/skill_tools/cli/report_cmd.py` — `report` コマンド
- `tools/skill-tools/tests/test_report.py`

### 変更

- `tools/skill-tools/skill_tools/cli/__init__.py` — `report` を「状態・設定」のまとまりに登録
- `tools/skill-tools/skill_tools/cli/skills.py` — `list-skills --with-counts`
- `tools/skill-tools/README.md` / `docs/commands.md` / `docs/projects.md`
- `tools/skill-tools/pyproject.toml` — 版を上げる（minor）
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` — `meta.version` を上げる
- `maintenance/docs/skill-tools-contract.md`

## 決定事項・注意点／落とし穴

| 決定                                                                                                             | 理由                                                                                          |
| ---------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| 「現在の導入数」は manifest から毎回数え、イベントから逆算しない                                                 | イベントは導入前の分や手作業の削除を含まない。今の状態の正本は manifest                       |
| 集計の単位は canonical ID。canonical ID が変わったスキル（2026-11 の再編など）は別のスキルとして数える           | 旧 ID と新 ID の対応表がない。対応付けが要るなら後で別途足す                                  |
| 範囲はこの PC だけ。`--json` は複数 PC の出力を手で足し合わせられる形（ID ごとの数値だけ、パスを含まない）にする | 外部への送信をしない（台帳プランの決定）。JSON にパスを入れないので、共有しても場所が漏れない |
| 同じスコープで複数の target に入れたスキルは 1 と数える                                                          | 指標は「何か所のプロジェクトで使われているか」                                                |
| `--offline` は台帳・manifest・イベントだけで集計し、カタログ・管理外コピーは使わない                             | ネットワークなしで素早く見られるようにする                                                    |

- 落とし穴: 台帳に `missing`・`unreadable` のスコープがあれば集計から外し、外した件数を stderr に出す（数が黙って減らないように）。
- 落とし穴: `events.jsonl` に壊れた行があれば飛ばして件数を stderr に出し、集計全体は止めない。
- 落とし穴: スキル公開サイト（`site/skills-site/`）に人気として出す案は対象外。PC ごとの数しかなく、出すには集計の送信が要るため。

## ルール更新ポイント

- `tools/skill-tools/docs/projects.md`: `report` の数の定義（現在の導入数・管理外コピー・累計・`adopt` を数えないこと）と、PC 単位であること。
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`: 「どのスキルがよく使われているか・使われていないか」→ `report`（呼び出し回数ではなくインストール数の指標であること）。
- `maintenance/docs/skill-tools-contract.md`: コマンドの表に `report`。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「集計（report.py）＋テスト」「`report` コマンド・`list-skills --with-counts`」「ドキュメント・SKILL.md・contract」の 3 項目。

## 計画との差分

- `events.py` に壊れた行を数えて飛ばす `read_events_lenient` を足した（既存の `read_events` は壊れた行で止まるため）。`report` の出力に `catalog` 列（カタログにある ID か）を足した。`list-skills` には JSON 出力が無いので `--with-counts` は TSV の列だけ。
- フックの `current` は同じスコープの複数エージェントを 1 と数え、イベントはエージェントごとに 1 件。管理外の `modified` で同名候補が複数あるものは数えない。台帳から外す対象に `no-manifest` も含めた。manifest を持たないディレクトリは台帳に無いので、管理外のコピーだけのプロジェクトは数えない（`docs/projects.md` に記載）。

## 完了記録

- 完了範囲: `skill-tools report`（`--json` / `--kind` / `--since` / `--sort` / `--offline`）、`list-skills --with-counts`、`docs/commands.md`・`docs/projects.md`・README、skill-tools 0.13.0、`skill-tools-cli` SKILL.md 1.2.20、`maintenance/docs/skill-tools-contract.md` のコマンド表。
- 検証: `uv run pytest tools/skill-tools/tests` 621 passed（新規 `test_report.py` 9 件を含む）、`ruff check` 通過。この PC の実データで `skill-tools report --offline` が台帳から集計できることを確認。
- 差分: 上の「計画との差分」のとおり。
- 削除の保留: `depends_on` の project-registry プランの文書が `planning-breakdown` のまま（コードは tools の f54e5fb で実装済み）なので、このファイルの削除はそちらの完了処理まで保留する。
