---
type: Plan Step
status: planning-breakdown
---

# Step 2: コミットできる lockfile と `sync-skills --locked`

## やること

- プロジェクトのルートに `skill-tools.lock`（YAML）を置き、管理下のスキル（とフック）ごとに canonical ID・bundle 名・target・方式・source の識別子・commit（GitHub のとき）・版・バンドル全体の hash を記録する。
- 設定 `lockfile: true` のプロジェクトでだけ、manifest を書き換える操作（install / update / remove / sync、hooks も）の成功後に lockfile を書き直す。既定はオフ。`--global` では書かない。`skill-tools lock` で、設定に関わらずその場で 1 回書き出せる。
- `sync-skills --locked`: lockfile と、今の source から作ったバンドルを比べ、hash が一致しないスキルがあれば何も変えずに終了コード `4` で止まる。一致すれば通常の sync と同じく入れる。
- `installed-skills --check-lock`: manifest と lockfile がずれていれば一覧を出して終了コード `4`。manifest と lockfile だけを比べ、設定も source も読まない（`installed-skills` の今の性質を保つ）。
- link entry の hash は project の manifest に無い（`make_link_entry` は `files: {}`）。ストアの manifest から引く。ストアの entry が見つからなければ、lockfile の hash を `null` にして警告し、`--locked` はその entry で止まる。

## 読むべきファイル・実行推奨Grep

**記録する値の出どころを確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/install/manifest.py` の `normalized_source` — source の記録形式（local は project 相対 or 絶対パス）。lockfile では local のパスを書かず `type: local` だけにする
- 読む: `tools/skill-tools/skill_tools/source/__init__.py` — GitHub source が ref を commit SHA に固定する箇所（lockfile の commit の出どころ）
- 読む: `tools/skill-tools/skill_tools/install/manifest.py` の `bundle_file_hashes` — バンドル全体の hash を作る元

**書き込みの流儀に揃えるため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/install/installer.py` の `execute_file_transaction` / `_atomic_write_bytes` — lockfile を transaction に含めるか、確定後に書くか
- 読む: `tools/skill-tools/skill_tools/cli/skills.py` の `_command_sync`

## 触るファイル

### 新規

- `tools/skill-tools/skill_tools/install/lockfile.py` — lockfile の生成・読み込み・比較
- `tools/skill-tools/tests/test_lockfile.py`
- `tools/skill-tools/docs/lockfile.md`

### 変更

- `tools/skill-tools/skill_tools/cli/skills.py` / `cli/hooks.py` — 操作後の書き出し、`--locked`、`--check-lock`
- `tools/skill-tools/skill_tools/config/__init__.py` — `lockfile: true`
- `tools/skill-tools/skill_tools/install/store.py` — link entry の hash をストアの manifest から引く関数
- `tools/skill-tools/skill-tools.yaml.example` — `lockfile` の例
- `tools/skill-tools/README.md` / `docs/commands.md` / `docs/configuration.md`
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` — `meta.version` を上げる

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                        | 理由                                                                                                                   |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| lockfile は manifest（link entry はストアの manifest）から作る派生物で、manifest を書いた後に一時ファイル→rename で書く。transaction（journal）には含めない | lockfile が古くても作り直せる。journal の schema を増やさない                                                          |
| 自動の書き出しは既定でオフ（`lockfile: true` で有効）                                                                                                       | 既定でオンにすると、既存の他プロジェクトに未追跡のファイルが突然増える                                                 |
| `--locked` は「一致しなければ止まる」だけで、lockfile の commit へ source を巻き戻して入れることはしない                                                    | local source は作業ツリーなので巻き戻せない。GitHub の commit 固定取得は source の大きな変更になる。まず検出だけ入れる |
| hash は「バンドルのファイルごとの hash を並べた全体の hash」にし、ファイルごとの hash は lockfile に書かない                                                | lockfile をレビューで読める大きさに保つ。ずれた理由の詳細は manifest にある                                            |
| local source の場所（パス）は lockfile に書かない                                                                                                           | マシンに依存しない内容にするための lockfile                                                                            |

- 落とし穴: アンブレラ自身も `skill-tools.yaml` を使っている（README の取得手順）。lockfile をアンブレラにコミットするかはこのステップの最後に決め、コミットするなら `.gitignore` を確認する（`.skill-tools/` だけが ignore されているはず）。
- 落とし穴: 設定のトップレベルの未知のキーは `ConfigError` になる。`lockfile: true` をプロジェクトの `skill-tools.yaml` に書くと、旧版の skill-tools ではそのプロジェクトで全コマンドが終了コード `2` で止まる。`docs/configuration.md` の「この版で足したキーと、旧版での扱い」（台帳プランの Step2 で作る）に追記する。
- 落とし穴: `registry/local-configs.yaml` は「example だけコミットするローカル設定」の宣言。lockfile はローカル設定ではなくコミットする成果物なので、そこには載せない。

## ルール更新ポイント

- `tools/skill-tools/docs/lockfile.md`（新規）: 中身・いつ書き換わるか・コミットの推奨・`--locked` と `--check-lock`。
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`: 「チームや別の PC で同じスキル構成にしたい」→ lockfile をコミットし、`sync-skills --locked`。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「lockfile の生成と自動書き出し」「`--locked` と `--check-lock`」「ドキュメント・SKILL.md」の 3 項目。
