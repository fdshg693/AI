---
type: Plan Step
status: planning-breakdown
---

# Step 2: 管理操作のたびに台帳とイベントへ記録する

## やること

manifest を書き換える既存の操作が成功したあとに、Step1 の台帳登録とイベント追記を呼ぶ。

- 対象: `install-skills` / `update-skills` / `remove-skills` / `sync-skills`、`hooks install|update|remove|sync`、`store update`（リンク先の更新は各 referrer のプロジェクトの `update` イベントにはしない。ストアの操作として 1 件だけ記録する）。
- プロジェクトのスコープも `--global` も記録する。`--dry-run` は記録しない。
- `installed-skills` / `hooks installed` のような読むだけのコマンドでも、manifest があれば台帳の「最終確認時刻」だけ更新する（イベントは記録しない）。
- 無効化の手段として設定 `projects.record: false` と環境変数 `SKILL_TOOLS_PROJECTS_DISABLE=1` を用意する。`projects.record` は**グローバル設定でだけ**読み、プロジェクトの `skill-tools.yaml` に書かれていたら警告して無視する（下の落とし穴）。

## 読むべきファイル・実行推奨Grep

**記録を差し込む場所を特定するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/cli/skills.py` の `_apply_install` / `_apply_remove` / `_command_sync` / `_command_update` — トランザクションが確定する位置。記録はここで成功が確定した後に呼ぶ
- 読む: `tools/skill-tools/skill_tools/cli/hooks.py` — フック操作の確定位置
- 読む: `tools/skill-tools/skill_tools/install/scope.py` の `InstallScope` — project / global の区別（`is_global`）と root
- Grep: `write_manifest(` — manifest を書く箇所の一覧（記録漏れの確認用）

**設定の追加方法を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/config/__init__.py` の設定キーの検証（未知のキーをエラーにしているか）と `config init` が書く既定値
- 読む: `tools/skill-tools/skill_tools/runlog/__init__.py` — `SKILL_TOOLS_LOG_DISABLE` の扱い（環境変数による無効化の前例）

## 触るファイル

### 変更

- `tools/skill-tools/skill_tools/cli/skills.py` — 各操作の確定後に記録を呼ぶ
- `tools/skill-tools/skill_tools/cli/hooks.py` — 同上
- `tools/skill-tools/skill_tools/cli/store_cmd.py` — `store update` の記録
- `tools/skill-tools/skill_tools/config/__init__.py` — `projects.record` の読み込みと `config init` / `config show` への表示
- `tools/skill-tools/tests/test_cli.py`・`test_hooks_install.py`・`test_skills_sync.py` — 記録されること・`--dry-run` で記録されないこと・入れ直しが `reinstall` になること・記録失敗でも終了コードが変わらないことのテスト
- `tools/skill-tools/tests/conftest.py` — `SKILL_TOOLS_HOME` を一時ディレクトリへ向ける autouse fixture
- `tools/skill-tools/docs/configuration.md` — `projects.record` と、新しいキーの旧版での扱い

### 新規

- なし（記録の呼び出しは Step1 のモジュールを使う）

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                                                                                    | 理由                                                                                                                                                                       |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 記録は CLI 層（`cli/skills.py` 等）から呼び、`installer.py` の中には入れない                                                                                                                                                                                                            | installer はストアの内部でも使われる（ストアのルートを install root として扱う）。installer に入れるとストアへの配置まで「プロジェクトへのインストール」として数えてしまう |
| 1 回のコマンドで複数のスキルを入れたら、スキルごとに 1 イベント                                                                                                                                                                                                                         | 集計の単位はスキル                                                                                                                                                         |
| `install` を記録するのは、そのスコープの manifest にその canonical ID が無かったときだけ。既に管理下の canonical ID を入れ直した場合（管理下の entry への `--overwrite`、copy と link の切り替え、別の `--target` への追加）は `reinstall` として記録し、累計インストール回数に数えない | 指標が「何回インストールされたか」なので、同じスコープでの入れ直しで水増ししない                                                                                           |
| `--overwrite` で manifest 管理外の配置を置き換えた場合は、その canonical ID が manifest に無ければ `install`                                                                                                                                                                            | 利用者から見れば新しく入れた操作                                                                                                                                           |
| `update` は中身が変わった entry だけ記録し、`unchanged` は記録しない。link entry も、`update-skills` で中身が変わったならそのプロジェクトの `update` として記録する                                                                                                                     | 「更新回数」が実際の変化を表すようにする                                                                                                                                   |
| `store update` は、スコープ `store` のイベントとして entry ごとに 1 件記録する。`update-skills` がストアを更新した分は、ストアのイベントとしては記録しない                                                                                                                              | 同じ更新を二重に数えない。ストアのイベントは集計の「更新回数」に入れない（[install-report](../../skill-tools-install-report.md) は project / global だけを数える）         |

- 落とし穴: 記録の呼び出しを例外で包み忘れると、台帳が壊れているだけでインストールが失敗扱いになる。Step1 の「書き込み側は警告だけ」の関数を必ず通す。
- 落とし穴: プロジェクトのロックを持ったまま台帳のロックを取らない（Step1 の決定事項）。`with _project_install_lock(...)` のブロックの外で呼ぶ。
- 落とし穴: テストが実ホームの台帳へ書かないようにする。今 `SKILL_TOOLS_HOME` を一時ディレクトリへ向けているのは `isolated_home` fixture だけで、autouse ではない。`tests/conftest.py` に autouse の fixture を足す。
- 落とし穴: 設定のトップレベルの未知のキーは `ConfigError` になる（`config/__init__.py` の検証）。新しいキーをプロジェクトの `skill-tools.yaml`（他のプロジェクトではコミットされ得る）に書くと、旧版の skill-tools では全コマンドが終了コード `2` で止まる。`projects.record` をグローバル設定だけにするのはこのため。`docs/configuration.md` に「この版で足したキーと、旧版での扱い」を書く。

## ルール更新ポイント

なし（Step3 でまとめて書く）。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「skills 系の記録」「hooks・store の記録」「設定・無効化」の 3 項目。
