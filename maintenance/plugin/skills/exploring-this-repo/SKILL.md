---
# 前提: 対象は常にこのリポジトリのルート。codegraph が PATH にあり `.codegraph/` があること。
# 同梱: scripts/snapshot_indexed_layout.py — 索引の status / files --max-depth 2 と、ディスクにあって索引に無いトップレベル名を注入する。
# 地図の取り方そのものは codegraph-docs（一般）。このスキルは「このリポジトリでは何をグラフに頼らないか」だけを足す。
# ai-tools.yaml には登録しない。
name: exploring-this-repo
description: Maps this repository's indexed code layout versus docs, skills, and SSOTs, then routes the next lookup. Use when starting a session here, when asked what the repo is or where something lives, or before grepping the whole tree for an unfamiliar area.
meta:
  tag: []
  requires_repo_tools: none
  requires_env: none
  dependencies: none
  requires_install: npm i -g @colbymchenry/codegraph
  requires_hooks: none
  requires_skills: codegraph-docs, discovering-skills, meta
  status: experimental
  description: このリポジトリの地図（索引に載るコード vs 載らない docs/スキル/SSOT）と次の参照先
  version: 1.0.22
---

!`python ${CLAUDE_SKILL_DIR}/scripts/snapshot_indexed_layout.py`

# このリポジトリを探す

ここは単一アプリではなく、AI コーディングツールの設定・プラグインと `tools/` の寄せ集め。上のスナップショットは **CodeGraph が索引したソースだけ**。上に注入が無いときは先に同梱スクリプトを実行する。

フォルダの用途は索引から推測しない。[README.md](../../../../README.md) を `Read` する。

## 大枠

| 区分                    | パス                                                                                                                        | 中身                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ----------------------- | --------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| サブモジュール（10 個） | `skills/`・`tools/`・`agent-compat/`・`site/`・`workflow/`・`infra/`・`templates/`・`mcps/`・`experiments/`・`chat-skills/` | 汎用スキル、CLI と `_plugin/my-tools`、マルチ AI 対応（フックの `hooks/`・ログ検索の `logs/`・開いているセッションの一覧と操作の `sessions/`・付属スキルの `_plugin/agent-compat-tools`）、公開サイト、カスタマイズして使うワークフロー（CLI ラッパー・sandbox・schedule）と付属スキルの `_plugin/workflow-tools`、インフラ定義（`ai-logs`）、運用テンプレート（`core/`・`starter/`）、MCP サーバー（`dynamic_prompt`・`memo`）、長期の実利用ケースと成果物、ブラウザの AI チャット用スキル |
| アンブレラ本体          | `maintenance/`・`registry/`・`docs/`・`plans/`、`.claude/` 等の設定                                                         | 保守用プラグイン・スクリプト・規約、SSOT yaml、利用者向け docs、アンブレラのプランと共通のルール（サブモジュールのプランは各 `<submodule>/plans/`。一覧は `just plans`）                                                                                                                                                                                                                                                                                                                    |

サブモジュールの中のファイルを変えたら、そのリポジトリでコミットしてからアンブレラでポインタを更新する 2 段階（[committing](../committing/SKILL.md)）。`git ls-files`・`git grep` はサブモジュールの中を返さないので、中を探すときはそのサブモジュールで実行するか `rg` を使う。

## 次にどれを見るか

1. **索引に載っているディレクトリ**（`tools/`、`skills/plugins/` のスクリプト、`maintenance/scripts/`、`agent-compat/hooks/agent-tooling/` のフック実装、`agent-compat/logs/agent-logs/` のログ読み取り、`agent-compat/sessions/agent-live/` のセッション一覧と操作など）— パスを特定してから [codegraph-docs](../../../../skills/plugins/topics/skills/codegraph-docs/SKILL.md)。広い explore（「このリポジトリはどう動く」）はしない。コードの流れ・定義・呼び出し関係はこちら。
2. **テキストのローカル参照**（Markdown / SKILL.md / `.txt` のファイルリンク、リンク切れ、あるファイルを指している文書）— [textgraph](../../../../tools/_plugin/my-tools/skills/textgraph/SKILL.md)。広い grep の前に、`textgraph impact <path>` でそのファイル（コードや設定でもよい）を指す文書を、`textgraph impact --changed` で自分の変更に合わせて直し忘れた文書を見る。
3. **索引に無いトップレベル** — 中身の種類で振り分ける。
   - `SKILL.md` を探す / どのスキルを読むか → [discovering-skills](../discovering-skills/SKILL.md)
   - このリポジトリ自身のメンテ規約 → [meta](../meta/SKILL.md)（`maintenance/docs/`）
   - 何をどこに置くか（`skills/plugins/`・各 `_plugin/`・`maintenance/`・`registry/` の境界） → [repo-layout](../../../docs/repo-layout.md)
   - 運用テンプレートを変える・導入済みのもの（`plans/` など）を更新する → [VERSIONING.md](../../../../templates/core/VERSIONING.md)（版と配り方）。`plans/` の `AGENTS.md`・`guides/`・`references/`・スクリプトは `templates/core/plans` から配ったものなので、直すのは配布元
   - YAML の意味（`registry/` の `ai-tools.yaml` / `repo-tools.yaml` / `meta_field.yaml` ほか） → そのファイルを `Read` し、対応する `maintenance/docs/` へ
4. **どこを直すべきか**（複雑・未使用・重複が多い箇所、大きすぎるファイル・クラス、リファクタの候補）— 索引ではなく [finding-refactor-targets](../finding-refactor-targets/SKILL.md)（`just analyze` のホットスポットと大きさの表）。候補を決めてから codegraph で影響範囲を取る。
5. どれにも当てはまらなければ、README が指すそのフォルダの README / `docs/index.md` を `Read` する。リポジトリ全体を grep しない。

## サブモジュールだけを開いているとき

起動ディレクトリが `skills/`・`tools/`・`agent-compat/`・`site/`・`workflow/`・`infra/`・`templates/`・`mcps/`・`experiments/`・`chat-skills/` のどれかなら、このスキルは Junction で見せていないので通常は起動されない。アンブレラのルートは `..`（`.umbrella-root` がある場所）で、`.codegraph/` もアンブレラにしかない。地図はアンブレラ側で取り、そのサブモジュールの `AGENTS.md` と `.links.yaml`（`.claude/skills/` と `_umbrella/` に何が見えているか）を先に読む。サブモジュールの中から辿れるアンブレラのフォルダは `_umbrella/<name>` だけで、それ以外はアンブレラで開き直したほうが早い（[repo-layout](../../../docs/repo-layout.md#サブモジュールを単体で開く)）。

## やらないこと

- 概要を `codegraph explore` の広い問いで取ろうとする
- スナップショットの木だけを見てフォルダの役割を言い切る
- `docs/` や `SKILL.md` 本文の参照関係を codegraph に期待する（テキストのローカルリンクは textgraph）

## このスキルの位置づけ

`maintenance/plugin/` はこのリポジトリ自身のメンテナンス用であり、ユーザー向けプラグインではない。`ai-tools.yaml` へ登録しないこと。
