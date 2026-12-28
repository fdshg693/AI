---
type: Design Decision
title: スキルの危うさランキングとドッグフーディング周回
description: Explains how this repository picks the skill most likely to be broken or stale (skill-risk ranking from git history, volatility rules, changed dependencies, the dogfooding ledger and skill-tools feedback), dogfoods it in an isolated claude -p session, records the result and fixes it — and how this differs from upstream-docs-sync and audit-skills. Use when deciding which skill to fix next, interpreting the skill-risk output, editing maintenance/skill-risk/*.yaml, or running the skill-dogfooding cycle.
tags: [maintenance, skills, repo-wide]
generated: { by: reference_agent/claude-opus-5-5, at: 2026-11-19T00:00:00Z }
status: draft
---

# スキルの危うさランキングとドッグフーディング周回

リポジトリ全体の `SKILL.md`（130 件前後）のうち、いま一番壊れている・古い可能性が高いものを根拠付きで選び、実際に使って確かめ（ドッグフーディング）、直す。1 回の周回で直すのは 1 スキル。手順は [skill-dogfooding](../plugin/skills/skill-dogfooding/SKILL.md) スキル、ランキングは `just --justfile maintenance/scripts/justfile skill-risk`（[rank_skill_risk.py](../scripts/skill/query/rank_skill_risk.py)）。

```mermaid
flowchart LR
  R[skill-risk ランキング] --> P[1 件選ぶ]
  P --> N[メモがあれば<br/>棚卸し]
  N --> D[隔離 claude -p で<br/>ドッグフーディング]
  D --> L[記録<br/>台帳 + skill-tools feedback]
  L --> F[改善とコミット]
  F --> L2[台帳を fixed に]
  L2 -.次回の入力.-> R
```

## 対象

6 ルート（`skills/plugins/`・`tools/_plugin/`・`agent-compat/_plugin/`・`workflow/_plugin/`・`chat-skills/_plugin/`・`maintenance/plugin/`）の `SKILL.md` から、祖先にも `SKILL.md` がある入れ子と `meta.status: deprecated` を除いたもの。`.claude/skills/`（skills sync のコピー）・`temp/`・`templates/.claude/skills/` は同じスキルを二重に数えるので含めない。スキルのキーは skill-tools と同じ canonical ID（リポジトリ相対の `.../SKILL.md` パス）。

## 危うさの要因

点数 1 個ではなく、要因ごとの内訳と並べて出す（`--json` で全部見える）。選んだ理由を確かめられないとランキングを信用できないため。

| 要因                     | 取り方                                                                                                                                                                               | 手で書くか |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------- |
| 最後の変更               | スキルのディレクトリ配下を触った最新の実質コミット（git）。一括書き換え（件名 `refactor(repo)`・`chore(repo): import`、または 100 ファイル超）と、`repo-notes/` だけの変更は数えない | しない     |
| 変更頻度                 | 直近 30 日の実質コミット数                                                                                                                                                           | しない     |
| 最後のドッグフーディング | 台帳 `maintenance/skill-risk/dogfood.yaml` の日付と判定                                                                                                                              | 周回で書く |
| 変化しやすさ             | `maintenance/skill-risk/volatility.yaml` の規則（個別の上書き → 最長 prefix → 既定）。外部ツールの仕様が題材なら high、自作ツール・リポジトリ構成なら medium                         | 規則だけ   |
| 依存先の変化             | `meta.requires_repo_tools`・`needs_skills`・`requires_skills` の先が、スキルの最後の変更より後に変わったか                                                                           | しない     |
| 未対応 fb                | 最後のドッグフーディングより新しい `skill-tools feedback add` ファイルの数                                                                                                           | しない     |

アンブレラもサブモジュールも履歴は 2026-11-10 の取り込みから始まる。それ以降に実質的な変更がないスキルは「基準日（2026-11-10 以前）」として基準日から数える。git の日付が取れないスキルは「不明」として上位に出す（確かめられないものは危うい扱い）。

### 合成点

```text
変化しやすさの重み（high 3 / medium 2 / low 1）× 最後の変更と最後のドッグフーディングの新しい方からの日数
+ 変更頻度 + 変わった依存先 + 未ドッグフーディング / 台帳の needs-fix + 未対応 fb（+ 不明）
```

重みの値はスクリプト先頭の定数が正本。ドッグフーディングした直後のスキルは日数が 0 に戻るので上位から消え、`needs-fix` のまま直さなかったものは加点で上位に残る。

利用頻度（`agent-logs` の Skill 呼び出し回数）は入れていない。Skill ツールを通らない使われ方（`Read` で直接読む、他スキルから参照される）が多く、回数が利用頻度の代わりにならないため。

## リポジトリごとのメモの棚卸し

スキルの `repo-notes/<repo_id>/` にあるメモは、周回で選んだスキルの分だけを、ドッグフーディングの前に棚卸しする（[手順](../plugin/skills/skill-dogfooding/SKILL.md#メモがあれば棚卸しする)）。残す・消すなどの基準の正本は [repo-notes.md](../../tools/skill-tools/docs/repo-notes.md#棚卸し元のスキルを管理する側)。

- 専用の定期実行は作らない。周回はどのみち 1 スキルを選んで読むので、そのときに一緒に見れば足りる。選ばれないスキルのメモは見られないままになる。メモが増えて足りなくなったら見直す。
- メモを足す・直すだけの変更は、最後の変更・変更頻度・依存先の変化のどれにも数えない。スキル本文を確かめたことにはならず、数えると順位が下がって選ばれにくくなるため。

## 手で書く入力（`maintenance/skill-risk/`）

- `volatility.yaml` — 変化しやすさの規則。新しいプラグインを足して「規則なし（no rule）」と出たら、ここに prefix を足す。`SKILL.md` の `meta:` に足さないのは、足すと全スキルの `meta.version` を上げることになるため。
- `dogfood.yaml` — スキルごとの最新のドッグフーディング 1 件（日付・判定 `ok`/`needs-fix`/`fixed`・`fb` ファイル名・`note`・改善コミット `fix: <repo>@<short-hash>`）。履歴は git にある。手で編集せず、[record_dogfood.py](../plugin/skills/skill-dogfooding/scripts/record_dogfood.py) で書く。

`registry/` に置かないのは、読むのがランキングのスクリプト 1 本だけで、複数の生成物・検査が読む SSOT（[repo-ssot-pattern](./repo-ssot-pattern.md)）に当たらないため。

ドッグフーディングの記録は 2 か所に分ける。本文（何が起きたか）は `skill-tools feedback add`（[tool-companion-skills](./tool-companion-skills.md)）、日付と判定は台帳。FB の保存先は gitignore されていて端末をまたげないので、ランキングの入力にはコミットする台帳を使う。そのため「未対応 fb」の列だけは端末によって変わりうる。`--fb` はカタログ（`ai-tools.yaml`）に登録されたスキルしか受け付けないので、`maintenance/plugin/` のスキルは `fb` 列が `n/a` になり、本文の要点を台帳の `note` に書く。

## ドッグフーディングの方法

隔離した `claude -p` に対象プラグインだけを `--plugin-dir` で読み込ませ、スキル名を出さない現実的な依頼を渡す。stream-json の `Skill` の `tool_use` で、description による自動起動まで確かめられる。Agent ツールのサブエージェントは親セッションと同じスキル集合しか持たないので、この確認には使えない。

`disable-model-invocation: true` のスキルは `/plugin:skill <依頼>` で起動する。スラッシュ起動は stream-json に `Skill` の `tool_use` を残さず、存在しない名前を渡してもエラーにならない。そのため、依頼文の先頭の名前が期待するスキルで、かつ `init` イベントの `slash_commands` に載っているときに `INVOKED (slash command)` と判定する。

[run_dogfood.py](../plugin/skills/skill-dogfooding/scripts/run_dogfood.py) が次の形で起動し、生の stream-json を作業ディレクトリに保存して要約だけを返す。

- `--setting-sources ""`・`--strict-mcp-config` — ユーザー・プロジェクトの設定、フック、他のプラグイン、アカウントの MCP を切り離す
- `--permission-mode dontAsk` と許可リスト — 許可リスト外のツールは確認なしに拒否される。既定は読み取り系だけで、スキルが実行するコマンドはシナリオごとに足す
- `--disallowedTools` — push・PR・Issue・`gh api`・クラウド CLI などの外部への書き込みを、広い許可を足しても常に拒否する。スキルが内側で実行する `claude` も既定で拒否する。外側の拒否リストと `--max-budget-usd` は内側に効かず、内側は利用者の設定で動くため。`claude` への委譲を試すシナリオだけ `--allow-nested-claude` を付けると、権限確認を外す指定を含む `claude` だけの拒否に替わり、費用の上限か読み取り専用の `--tools` が無い実行は要約の「warnings」に出る
- 作業ディレクトリは scratch。`--no-session-persistence`

スキルの動的コンテキスト（`` !`...` ``）も許可の対象になる。許可を渡し忘れると、スキルは起動しても中身が空のまま進むので、要約の「tool errors」で気づける。

## 他のメタスキルとの棲み分け

| 仕組み                                                                           | 見るもの                                                                                                                       | 起点                         |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ | ---------------------------- |
| skill-dogfooding（本書）                                                         | 実際に使って壊れていないか。全スキルが対象                                                                                     | 危うさランキング             |
| [upstream-docs-sync](../plugin/skills/upstream-docs-sync/SKILL.md)               | 上流のドキュメント・CLI ヘルプの差分。`targets.toml` に載せた対象（cc-knowledge・ai-tools-knowledge・chat-apps-knowledge）だけ | 上流のスナップショットの差分 |
| `audit-skills`（Workflow）                                                       | ベストプラクティスに沿った書き方か。多数を一括で採点（費用大）                                                                 | 対象パスの指定               |
| [writing-skill](../../skills/plugins/cc-knowledge/skills/writing-skill/SKILL.md) | 書き方の基準そのもの。改善時の正本                                                                                             | —                            |

ドッグフーディングで「上流の仕様が変わっていた」と分かったスキルは、その上流が `upstream-docs-sync` の対象なら、そこで差分を取ってから直してもよい。

## 関連

- [skill-tool-relations](./skill-tool-relations.md) — 依存先の変化の元になる辺（`requires_repo_tools`・`needs_skills`・`requires_skills`）
- [skill-md-commits](./skill-md-commits.md) — 改善したスキルをコミットするときの `meta.version` バンプ
- [skill-improving-meta-skills](./skill-improving-meta-skills.md) — メタスキル層の全体
