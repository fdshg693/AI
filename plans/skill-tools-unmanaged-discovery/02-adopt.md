---
type: Plan Step
status: implementing-done
---

# Step 2: `adopt` で管理下に入れる

## やること

`skill-tools adopt [--project-dir P | --global] [--dry-run] <path|name>...` を足す。

- Step1 の判定が `identical` のディレクトリだけを、ファイルを動かさず manifest に `copy` 方式の entry として記録する（source は今の設定の source、target は見つかった配置先から逆引き）。
- `modified` は取り込まず、`install-skills --overwrite <canonical ID>` を案内して終了コード `4`。`unknown` は終了コード `2`。
- `--all` で、スコープ内の `identical` をすべて取り込む。
- 取り込んだら project-registry の台帳とイベントに記録する（イベントの操作は `adopt`。累計インストール回数には数えない）。

## 読むべきファイル・実行推奨Grep

**manifest への書き込み方を揃えるため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/install/manifest.py` の `make_entry` — copy 方式の entry の組み立て（版・hash・source）
- 読む: `tools/skill-tools/skill_tools/install/installer.py` の `_project_install_lock` / `recover_transaction` / `execute_file_transaction` — manifest だけを書き換える操作でも lock と journal を通す
- 読む: `tools/skill-tools/skill_tools/install/installer.py` の `resolve_install_target` — target と destination の対応（逆引きに使う）

**記録の流儀を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/projects/events.py`（project-registry プランで作る）— イベントの操作の種類に `adopt` を足す

## 触るファイル

### 変更

- `tools/skill-tools/skill_tools/install/unmanaged.py` — 取り込みの計画と実行
- `tools/skill-tools/skill_tools/cli/skills.py` / `cli/__init__.py` — `adopt` の登録（「スキル」のまとまり）
- `tools/skill-tools/skill_tools/projects/events.py` — 操作 `adopt` の記録（種類自体は台帳プランの Step1 で定義済み）
- `tools/skill-tools/pyproject.toml` — 版を上げる（minor）
- `tools/skill-tools/README.md` / `docs/commands.md`
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` — `meta.version` を上げる
- `maintenance/docs/skill-tools-contract.md`

### 新規

- `tools/skill-tools/tests/test_adopt.py`

## 決定事項・注意点／落とし穴

| 決定                                                                   | 理由                                                                                   |
| ---------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| 取り込み時に hash をもう一度取り、Step1 の判定から変わっていれば止まる | 一覧を見てから取り込むまでの間に編集された場合に、drift した entry を作らない          |
| `adopt` は累計インストール回数に数えない                               | 新しく入れた操作ではなく、既にある配置の記録漏れを埋める操作。数えると集計が二重になる |
| 同じ canonical ID が同じ target で既に manifest にあれば止まる         | 1 つの target に同じスキルの entry を 2 つ作らない                                     |

- 落とし穴: ホームやその祖先をプロジェクトとして扱わない規約（`ensure_project_root_allowed`）は adopt にも適用する。ホームの `.claude/skills` の管理外スキルは `--global` で取り込む。
- 落とし穴: global の配置先で見つけたものを project の manifest に記録しない（スコープを取り違えない）。
- 落とし穴: target の逆引きが一意にならないことがある（既定の `.claude/skills` と同じ destination を持つ名前付き target がある、など）。候補が複数なら止まり、`--target` で指定させる（target 省略の entry として記録したいときは `--target default` のような明示が要る。指定方法は実装時に決め、docs に書く）。

## 実行中に判明した変更

- target の逆引きは、各 target（target 無しを含む）で `resolve_install_target` した配置先が見つかったディレクトリと一致するかで決めた。ディレクトリ名がスキル名と違うと一致せず終了コード `2`。複数一致は `--target <name>`、target 無しは `--target default`。
- 選択子で選んだものに 1 つでも取り込めないもの（`modified`・`store-link` は `4`、`unknown`・target 不定は `2`）があれば何も記録しない。`--all` だけは `skip:` と出して飛ばし、終了コード `0`。
- `store-link`（ストアを指すリンクの記録漏れ）は adopt せず、`install-skills --mode link --overwrite` を案内する。
- manifest だけを 1 回の atomic な置換で書くので journal は使わない（`record_entry_versions` と同じ）。lock と `recover_transaction` は通す。`lockfile: true` の自動書き直しの対象に `adopt` を足した。
- 詳細は [progress/99-completion.md](progress/99-completion.md)。

## ルール更新ポイント

- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`: 「手で置いた・旧版で入れたスキルを管理下にしたい」→ `installed-skills --unmanaged` → `adopt`。変更ありのコピーは `install-skills --overwrite`。
- `maintenance/docs/skill-tools-contract.md`: コマンドの表に `adopt`。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「adopt の計画・実行・テスト」「ドキュメント・SKILL.md・contract」の 2 項目。
