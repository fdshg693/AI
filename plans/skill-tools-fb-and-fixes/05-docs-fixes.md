---
type: Plan Step
status: implementing-done
---

# Step 5: 事後レビューで見つかったドキュメントの問題

> [00-overview.md](00-overview.md) の続き。指摘の全文は [rough/02-review-findings.md](rough/02-review-findings.md) の「ドキュメントの問題」。

## やること

- **オプションの記載漏れ**: `sync-skills` の書式に `--update` / `--no-update` / `--locked`、`docs/hooks.md` の `hooks sync` の書式に `--update` を足す。
- **事実と違う記述**: `docs/projects.md` の「台帳・イベントのファイルが読めないと `projects` が止まる」から、イベントを外す（`projects` は `events.jsonl` を読まない）。
- **説明の不足**: どの target からも参照されない `skills.<id>.destinations.<t>` は警告ではなく `ConfigError`（終了コード 2）になること、`report` の `updates` はリンクしているプロジェクトの数ではないことを書く。
- `maintenance/docs/skill-tools-contract.md` の目的別コマンド表に、`projects` と `fb list` / `fb resolve` を足す。
- agent-compat のフックの `AGENTS.md` が指す「既定表は skill-tools の README」を、`docs/hooks.md` へ直す。
- skill-tools の docs 内のリンクとアンカーが実在することを確かめるテストを足す。

## 読むべきファイル

**直す箇所を確認するため（優先度: 高）**

- Grep: `\]\((\S+\.md)?#` in `tools/skill-tools/README.md`・`tools/skill-tools/docs/` — アンカー付きリンクの全件
- 読む: `tools/skill-tools/docs/commands.md` の「スキル」「状態・設定」、`docs/projects.md`、`docs/configuration.md` の「効かない組み合わせの警告」

**既存のリンク検査を確認するため（優先度: 低）**

- 読む: `maintenance/scripts/reorg/check_links.py` — アンカーの検査に流用できるか

## 触るファイル

### 新規

- `tools/skill-tools/tests/test_docs_links.py`

### 変更

- `tools/skill-tools/docs/commands.md`・`docs/configuration.md`・`docs/hooks.md`・`docs/projects.md`・`README.md`
- `maintenance/docs/skill-tools-contract.md`
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md`

## 決定事項・注意点／落とし穴

- ラフプランの「アンカー切れ」は直さなくてよい。`docs/commands.md` に `<a id="status">`・`config-explain`・`self-update` が既にある。
- テストでは、見出しに加えて `<a id="...">` もアンカーとして数える。
- テストの対象は skill-tools の中で閉じるリンクだけにする。`tools` は単独でも clone されるので、アンブレラのファイルの有無に依存させない。
- 日本語の見出しのアンカーは GitHub の規則（小文字化・記号の除去・空白を `-` に）で作る。
- agent-compat は別サブモジュールなので、コミットも別になる。

## ルール更新ポイント

- なし

## 進め方

- **実行主体**: メイン。
- **TODO化**: (1) tools の docs とテスト、(2) agent-compat と maintenance の docs、の 2 TODO。

## 実行中に判明した変更

- `report` の `updates` の説明は `docs/projects.md` の「インストール数の集計」に書いた（`docs/commands.md` の `report` からはそこへリンク済み）。docs だけの変更なので CHANGELOG には書かず、版は pre-commit の自動バンプに任せた。
- リンク検査は `tests/test_docs_links.py` に GitHub のアンカー規則を自前で実装した（`check_links.py` はアンブレラ側にあり、`tools` 単独の clone では使えない）。
