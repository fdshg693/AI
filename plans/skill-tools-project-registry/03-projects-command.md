---
type: Plan Step
status: planning-breakdown
---

# Step 3: `projects` コマンドと既存プロジェクトの取り込み

## やること

- `skill-tools projects list [--json]`: 台帳のスコープごとに、ルート・最終確認時刻・スキル数・フック数・状態（`ok` / `missing`（ディレクトリが無い）/ `no-manifest` / `unreadable`）を出す。スキル数・フック数は各 manifest をその場で読む（source・network は使わない）。
- `skill-tools projects scan <dir>... [--depth N] [--dry-run]`: 指定したディレクトリの下から `.skill-tools/manifest.json` を探して台帳に登録する（導入前から使っているプロジェクトを取り込むため）。ストアの `referrers.json` に載っているプロジェクトも、引数なしの `projects scan --from-store` で取り込む。
- `skill-tools projects prune [--dry-run]`: ディレクトリが無い・manifest が無いスコープを台帳から外す。イベントは消さない。
- `skill-tools projects forget <path>`: 1 件だけ台帳から外す。
- 利用者向けの説明を `docs/projects.md` に書き、README・SKILL.md・contract を更新する。

## 読むべきファイル・実行推奨Grep

**コマンドの作り方を揃えるため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/cli/store_cmd.py` — `store list / update / gc` のサブコマンド構成と `--json` の出し方（`projects` も同じ形にする）
- 読む: `tools/skill-tools/skill_tools/install/store.py` の `list_entries` / `collect_garbage` / `Referrer` — referrers から project のルートを取り出す方法
- 読む: `tools/skill-tools/skill_tools/fs_links.py` の `is_link_like` — 走査で Junction・symlink を辿らないため

**manifest の読み方を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/install/installer.py` の `load_project_manifest` / `manifest_path`
- 読む: `tools/skill-tools/skill_tools/install/scope.py` の `is_home_or_ancestor` — ホームを project として登録しない

## 触るファイル

### 新規

- `tools/skill-tools/skill_tools/cli/projects_cmd.py` — `projects` のサブコマンド
- `tools/skill-tools/tests/test_projects_cmd.py`
- `tools/skill-tools/docs/projects.md` — 台帳の説明

### 変更

- `tools/skill-tools/skill_tools/cli/__init__.py` — `projects` を「状態・設定」のまとまりに登録
- `tools/skill-tools/skill_tools/install/store.py` — referrers のプロジェクトのルート一覧を返す関数（無ければ）
- `tools/skill-tools/README.md` — 代表コマンドに `projects list` を追加
- `tools/skill-tools/docs/commands.md` / `docs/safety.md`（終了コード）
- `tools/skill-tools/pyproject.toml` — 版を上げる（minor。このプランで 1 回）
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` — `meta.version` を上げる
- `maintenance/docs/skill-tools-contract.md` — コマンドの表

## 決定事項・注意点／落とし穴

| 決定                                                                                                  | 理由                                                                                                 |
| ----------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `scan` は明示したディレクトリの下だけを走査し、既定の走査先は持たない                                 | ドライブ全体の走査は遅く、意図しない場所（バックアップ・他人のフォルダ）を拾う                       |
| 走査は Junction・symlink を辿らず、`node_modules`・`.venv` など既存の既定除外ディレクトリを枝刈りする | リポジトリの規約（走査するコードは Junction を辿らない）と、フォールバック走査の除外リストを共有する |
| `prune` は確認なしで台帳だけを変える。プロジェクトのファイル・manifest・イベントは触らない            | 台帳から外しても、次の管理操作で自動的に戻る。失うものがない                                         |
| `list` で各 manifest を読むときは journal の復旧（`recover_transaction`）をしない                     | 読むだけのコマンドで他プロジェクトのファイルを書き換えない                                           |

- 落とし穴: 走査中にホームやその祖先の `.skill-tools/` を見つけても登録しない（0.6.0 以降、ホームは project のスコープとして扱わない）。
- 落とし穴: ストアの中（`store.path` 配下）にある `.skill-tools/` はストア自身の状態なので登録しない。

## ルール更新ポイント

- `tools/skill-tools/docs/projects.md`（新規）: 台帳の場所・中身・自動記録の対象と対象外・無効化の方法・プライバシー（絶対パスを含む、外へ送らない）。
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`: 「どのプロジェクトに入れたか分からない／入れたはずのスキルが見つからない」→ `projects list`、導入前から使っているプロジェクト → `projects scan`。
- `maintenance/docs/skill-tools-contract.md`: 目的別コマンドの表に `projects` の行を追加。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「list・forget・prune」「scan（ディレクトリ・ストア）」「ドキュメント・SKILL.md・contract」の 3 項目。
