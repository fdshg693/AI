---
type: Plan
status: implementing-done
order: 1/7
blocks:
  - ./skill-tools-project-registry/00-overview.md # 本プラン完了後に着手可（新機能の説明を docs/ の分割先へ書くため）
  - ./skill-tools-skill-versioning/00-overview.md # 本プラン完了後に着手可
  - ./skill-tools-unmanaged-discovery/00-overview.md # 本プラン完了後に着手可
  - ./skill-tools-destination-simplify.md # 本プラン完了後に着手可
---

## 実装ステータス

- [x] skill-tools の README を docs/ に分割し、`--help` をコマンド群ごとにまとめる

# skill-tools: ドキュメント分割と CLI の見せ方の整理 実装プラン

> skill-tools 改善シリーズ（全7本）の 1 本目。シリーズの順序: 本プラン → [project-registry](skill-tools-project-registry/00-overview.md) → [skill-versioning](skill-tools-skill-versioning/00-overview.md) → [fleet-ops](skill-tools-fleet-ops/00-overview.md) → [unmanaged-discovery](skill-tools-unmanaged-discovery/00-overview.md) → [install-report](skill-tools-install-report.md) → [destination-simplify](skill-tools-destination-simplify.md)。

## やること

- `tools/skill-tools/README.md`（約 45KB）を、概要・導入・よく使うコマンドだけの入口に縮め、詳細を `tools/skill-tools/docs/` のトピック別ページへ移す。**挙動は変えない**（文章の移動と、分割に伴うリンクの張り替えだけ）。
- `skill-tools --help` のサブコマンド一覧を「スキル」「フック」「ツール」「検索」「状態・設定」のまとまりで表示する（argparse の表示だけ。コマンド名・引数は変えない）。
- 後続プランが足すコマンド（`projects`・`status`・`report`・`adopt` など）の置き場所を、このプランで決めた分類に入れられるようにしておく。

## 読むべきファイル・実行推奨Grep

**分割の境界を決めるため（優先度: 高）**

- 読む: `tools/skill-tools/README.md` — `##`/`###` の節構成（Configuration、リンク方式とストア、バンドルコピーの除外/包含ポリシー、Commands、インデックス、Run logs、Safety and exit codes）。どの節がどのページへ移るかを決める
- 読む: `tools/skill-tools/skill_tools/cli/__init__.py` — サブパーサーの登録順と `--help` の生成方法
- Grep: `README.md#` を `tools/`・`skills/`・`maintenance/`・`docs/`・`site/` で検索 — README の節アンカーへの外部リンク（分割すると切れる）

**利用側への影響を確認するため（優先度: 中）**

- 読む: `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` と同フォルダの `README.md` — README のどこを参照しているか
- 読む: `maintenance/docs/skill-tools-contract.md` — 「CLI の使い方の正本は README」としている記述
- Grep: `skill-tools/README` をリポジトリ全体で検索（`site/tools-site/` が README を取り込んでいないか確認する）

## 触るファイル

### 新規

- `tools/skill-tools/docs/configuration.md` — 設定の層・source・index・targets・global 配置先
- `tools/skill-tools/docs/link-mode-and-store.md` — `--mode link` とストア
- `tools/skill-tools/docs/bundle-policy.md` — バンドルコピーの除外/包含ポリシー
- `tools/skill-tools/docs/hooks.md` — フックの配置先・登録ファイル・runner
- `tools/skill-tools/docs/commands.md` — コマンドごとの詳細な挙動（現 Commands 節の箇条書き）
- `tools/skill-tools/docs/index-and-search.md` — インデックスの鮮度ゲート・検索
- `tools/skill-tools/docs/safety.md` — transaction・journal・manifest schema・終了コード・Run logs

### 変更

- `tools/skill-tools/README.md` — 入口に縮める（Install / update、最小の設定、代表コマンド、docs/ への目次）。README 内のアンカー（`#self-update` など）を docs/ のページへ張り替える
- `tools/skill-tools/AGENTS.md` — 今は `@./README.md` だけ。README を縮めるとコードを触るエージェントに transaction・manifest・終了コードの規約が入らなくなるので、`@./docs/safety.md` を取り込み、docs/ の各ページへの案内を足す
- `tools/skill-tools/skill_tools/cli/__init__.py` — `--help` のサブコマンドをまとまりごとに表示（argparse は標準でサブコマンドのグループ分けを持たないので、独自の formatter か parser の description で組む）
- `tools/skill-tools/tests/test_cli.py` — `--help` の出力のテストを合わせる
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` と同フォルダの `README.md` — README の節への参照を docs/ のページへ張り替え（SKILL.md は `meta.version` を上げる）
- `maintenance/plugin/skills/discovering-skills/SKILL.md` — skill-tools の README への参照があれば張り替え（`meta.version` を上げる）
- `maintenance/docs/skill-tools-contract.md` — 「使い方の正本」の参照先に docs/ を追加
- `maintenance/docs/hook-distribution.md` — 「README に hooks の挙動」を `docs/hooks.md` へ
- `docs/integrations/cli-tools.md` — README への参照の確認
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md` — skill-tools の README への参照を確認（別のサブモジュールなので 2 段階コミット）

## 決定事項・注意点／落とし穴

| 決定                                                                           | 理由                                                                                                                                                        |
| ------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CLI は分割しない（スキル・フック・ツール・検索を 1 つの `skill-tools` に残す） | `skill-tools-cli` スキルや他プロジェクトの手順が単一の CLI を前提にしている。分割で得られるのは見通しだけで、それはドキュメントと `--help` の整理で得られる |
| 分割は文章の移動だけにし、内容の書き直しはしない                               | 移動と書き直しを混ぜると差分のレビューで欠落を見落とす。書き直しは後続プランで、その機能に触るときに行う                                                    |
| docs/ は OKF の frontmatter を付けない普通の Markdown にする                   | `tools/` の他ツールの README と同じ扱い。OKF は `maintenance/docs/`・`docs/` の知識バンドルの規約                                                           |

- 落とし穴: README は `uv tool install` の配布物で `pyproject.toml` の `readme` から参照され、`skill_tools/locations.py` の `readme_path()` が使っている。README のファイル名・場所は変えない。
- 確認済み: `site/tools-site/` は `release: true` のツールだけを取り込み、skill-tools は対象外。外部から README の節アンカーへのリンクも無い（README 内部のアンカーだけが切れる）。
- 落とし穴: editable でない `uv tool install git+...` では README も docs/ も入らない（`readme_path()` が `None`）。README の冒頭に GitHub 上の docs/ の URL を書き、どの入れ方でも辿れるようにする。
- 方針（シリーズ全体）: コマンド・設定・manifest の形を変えるプランは、それぞれ `tools/skill-tools/pyproject.toml` の版を minor で 1 回上げる。このプランは挙動を変えないので patch。
- 落とし穴: `tools/` はサブモジュール。tools の中でコミットしてから、アンブレラでポインタを更新する（2 段階コミット）。

## ルール更新ポイント

- `tools/skill-tools/README.md` の冒頭に「詳細は docs/。新しいコマンド・設定の説明は該当する docs/ のページに書き、README には代表例だけを足す」と 1 行書く（後続プランの書き先の規約）。
- `maintenance/docs/skill-tools-contract.md`: 使い方の正本の参照先に `tools/skill-tools/docs/` を加える。

## 進め方

- **実行主体**: メインのエージェント。README のアンカーへのリンク元の洗い出しは Explore サブエージェントに任せてよい。
- **TODO化**: 「docs/ への分割＋README の縮小」「`--help` のまとまり表示」「参照の張り替え（SKILL.md・contract・リンク元）」の 3 項目。

## 計画との差分

- `--help` のまとまりの見出しは、既存の help が英語なので `skills` / `hooks` / `tools` / `search` / `status & config` にした。`store` と `workflow` は `skills` に入れた。分類は `skill_tools/cli/__init__.py` の `COMMAND_GROUPS`（後続プランのコマンドはここに足す。足し忘れても末尾に表示され、テストが検出する）。usage のサブコマンド一覧は `<command>` に縮めた（エラー文の `argument command:` も `argument <command>:` になる）。
- `hooks` サブコマンドの詳細な箇条書きは `docs/commands.md` ではなく `docs/hooks.md` に置いた（`hook-distribution.md` などが「hooks の挙動」として 1 ページを指せるようにするため）。`commands.md` の「フック」節はリンクだけ。`repo-tools.yaml` の `description` locator は `docs/configuration.md` に置いた。
- `skill-tools-cli/SKILL.md` と `discovering-skills/SKILL.md` は README のセットアップ手順・全体の入口を指すだけで、README に残るため変更していない（`meta.version` も上げていない）。張り替えたのは同スキルの `README.md`（仕様の正本の記述）。
- `tools/skill-tools/.skill-tools` のコメントの参照先も `docs/bundle-policy.md` に変えた。

## 完了記録

- 完了範囲: README（68KB → 約 6KB）を入口に縮め、`tools/skill-tools/docs/` の 7 ページへ文章を移動。`AGENTS.md` に `@./docs/safety.md` と docs/ の案内を追加。`--help` のまとまり表示とテスト。参照の張り替え（skill-tools-cli の README、`skill-tools-contract.md`、`hook-distribution.md`、`docs/integrations/cli-tools.md`、agent-tooling の `hooks/AGENTS.md`）。`pyproject.toml` の版を 0.8.4 に。
- 検証: 移動前の README の 39〜380 行目の本文行がすべて docs/ のどこかにあることをスクリプトで確認（一致しなかった 6 行はリンクを張り替えた行）。`uv run pytest tools/skill-tools/tests` 459 passed、`uv run ruff check tools/skill-tools` 通過。`skill-tools --help` の表示を目視確認。
- 差分: 「計画との差分」節のとおり。
- 後続プラン（`blocks`）が残るため、このファイルの削除は保留。
