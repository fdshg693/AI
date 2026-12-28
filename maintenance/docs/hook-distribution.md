---
type: Design Decision
title: エージェントフックの正本・生成・配布
description: "Explains how this repository's AI-agent hooks flow from a single source (agent-compat/hooks/agent-tooling/agent_tooling/hooks/ scenarios with per-hook hook.yaml, Claude-only hooks included) through a build that inlines each hook into one self-contained file and aggregates generated/catalog.json, to distribution by `skill-tools hooks install/installed/update/remove` via the root repo-hooks.yaml, and how this repository self-installs its own hooks with `just hooks-install` instead of the retired .claude/scripts/hooks_manager.py. Use when adding or changing a hook, when wondering where a hook's source or registration lives, when .claude/hooks or a settings.json hooks entry looks stale, or when another project wants to install hooks from this repo."
tags: [maintenance, hooks, tools]
generated: { by: reference_agent/claude-opus-5-5, at: 2026-09-27T00:00:00Z }
status: stable
---

# エージェントフックの正本・生成・配布

## 全体の流れ

```text
agent-compat/hooks/agent-tooling/agent_tooling/hooks/scenarios/<id>/hook.yaml   ← 登録イベント・matcher・配布可否・依存（正本）
agent-compat/hooks/agent-tooling/agent_tooling/hooks/scenarios/<id>/body.py     ← 本体（agent-hook-kit で書いたフック。全ツールで 1 つ）
agent-compat/hooks/agent-hook-kit/agent_hook_kit/                               ← 道具（ビルダーは build/。共通の型で書いたフックには、型と変換も入る）
        │  just --justfile agent-compat/hooks/agent-tooling/justfile generate（lefthook も、フックとキットのソースの変更で再生成）
        ▼
agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/<agent>/<id>.*   ← 相対 import をインライン化した単一ファイル（コミットする生成物）
agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/catalog.json     ← 全 hook.yaml とファイル一覧の集約
agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/sourcemap.json   ← 配布ファイルの行 → 元のソースの行と再ビルドのコマンド（skill-tools hooks upstream が読む）
        │  registry/repo-hooks.yamlがカタログの所在を指す
        ▼
skill-tools hooks list / install / installed / update / remove
        │  ファイル配置 + 登録ファイル（.claude/settings.json / .codex/hooks.json / .cursor/hooks.json / .agents/hooks.json / .github/hooks/agent-tooling.json）へのマージ + manifest 記録
        ▼
利用先プロジェクト（このリポジトリ自身も `just hooks-install` で同じ経路に乗る）
```

対象エージェントは Claude Code / Codex / Cursor / Antigravity / GitHub Copilot / Kilo（Copilot は `agent_sessions`・`notify`・`protect_generated` だけ。リポジトリのフックは `.github/hooks/` に置くと cloud agent も読むので gitignore して手元専用にする）。Cline は stdin JSON の command hook 契約が無いため対象外。

**端末版の `grok`（Grok Build）も対象外で、このリポジトリのフックは 1 つも働かない。** `grok` は `.claude/settings.json` と `~/.claude/settings.json` の Claude Code 用のフックを読んで起動するが、配布物の先頭の判定（`GROK_HOOK_EVENT` があれば終わる）で何もせずに終わる。入力の形が違い、正しく判断できないため。**保護のフック（`protect_generated`）も効かない**ので、`grok` で開いたときは生成物の手編集を止められない。`grok` 2.0.25 の文書に基づき、実機では未確認。判定の無い古い配布物を入れたままの端末では、フックがそのまま動くので、`just hooks-update && just sub-agent-hooks-update`（グローバルは `hooks update --global`）で入れ直す。Agents Window と旧 CLI（`agent`）は、上の Cursor として対象に入る。

## 主要な決定

| 決定                                                                                                                                                                                                                                                                                                                                                                                                                                                        | 理由                                                                                                                                                                                                                                                                                                                                                                              |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| フックの正本は `agent-compat/hooks/agent-tooling/agent_tooling/hooks/` に一本化し、Claude 専用フック（旧 `.claude/hooks/*.py`）も scenario として置く。配布物は `generated/` だけ                                                                                                                                                                                                                                                                           | 生成→配布の経路を1本にし、skill-tools が読む場所を1箇所にする。共通ヘルパーはビルド時にインライン化されるので配布物に `_lib` が要らない                                                                                                                                                                                                                                           |
| メタデータは scenario ごとの `hook.yaml` に置き、ビルドが `generated/catalog.json` に集約する。docstring の `<hooks>` 契約は廃止                                                                                                                                                                                                                                                                                                                            | Python を import せずに読めるデータにし、skill-tools が agent-tooling の内部構造に依存しないようにする。二重管理を避ける                                                                                                                                                                                                                                                          |
| フックは全ツールで 1 つの `body.py` に `agent-hook-kit` の型で書き、ツールとの JSON のやり取りを自作しない（`agent-tooling` の `tests/test_hook_rules.py` が検査する）。ビルダーもキットに置き、`agent-tooling` は設定 `agent-hook-kit.toml` と起動口 `build.py` だけを持つ                                                                                                                                                                                 | 別のリポジトリのフックも同じビルダーで作り、同じ形のカタログを出せる。`skill-tools` の契約は変わらない                                                                                                                                                                                                                                                                            |
| `registry/repo-hooks.yaml` はカタログの所在だけを書く                                                                                                                                                                                                                                                                                                                                                                                                       | `repo-tools.yaml` と同じ「直下の SSOT を入口にする」入力契約に揃える。GitHub source でも2ファイルの取得で一覧できる                                                                                                                                                                                                                                                               |
| CLI は `skill-tools hooks <list\|install\|installed\|update\|remove>`                                                                                                                                                                                                                                                                                                                                                                                       | スキル用 `install` と選択子・オプションの意味が違うので、`workflow` と同じくグループ化する                                                                                                                                                                                                                                                                                        |
| インストール＝有効化。`enabled` フラグは持たない                                                                                                                                                                                                                                                                                                                                                                                                            | manifest で登録を追跡できれば「入れる/外す」で足りる。旧 `hooks.yml` の中間状態を再発明しない                                                                                                                                                                                                                                                                                     |
| 登録ファイルへは skill-tools が追加したエントリだけをマージ・削除する（所有権は manifest の hash）                                                                                                                                                                                                                                                                                                                                                          | 配布先には利用者自身のフックがある。旧 hooks_manager は `hooks` キーを丸ごと上書きしていた                                                                                                                                                                                                                                                                                        |
| 非 stdlib 依存は `hook.yaml` の `dependencies` で宣言し（ビルドが PEP 723 のブロックにする） `uv run --script` で起動する。リポジトリ構造前提のフックは `distributable: false`                                                                                                                                                                                                                                                                              | 単一ファイル配布を保ったまま依存付きフックも扱う。固有フックは自己インストールだけに許す                                                                                                                                                                                                                                                                                          |
| manifest は schema v2（スキル `entries` とフック `hooks`）。スキル・フック両方の書き込み経路が相手側を保持する                                                                                                                                                                                                                                                                                                                                              | 旧 installer はスキル操作のたびに manifest を丸ごと書き直していたため、そのままではフック記録が消える                                                                                                                                                                                                                                                                             |
| 端末ごとに変わるのは登録コマンドの Python の起動名と、Cursor・Copilot の起動失敗の扱いの書き方だけ。`runner: python` は skill-tools を実行した OS で決め、Windows は `python`、それ以外は `python3` を書く（Codex は `command`／`commandWindows` を持つので常に両方）。フック id・生成物・カタログ・`.claude/skill-tools.hooks.yaml` は OS で分けない                                                                                                       | 登録ファイルはどれも gitignore された端末ごとのファイル。macOS のフックのプロセスの PATH には `python3` しか無いことが多く、Windows の `python3` は Store のスタブが起動しうる。端末を移ったらその端末で `just hooks-update`（サブモジュールは `just sub-agent-hooks-update`）すれば揃う。`hooks-install`（sync）は導入済みのフックの登録を書き換えないので、これだけでは直らない |
| 既定はプロジェクト単位（CWD、`--project-dir` で変更）。`hooks install\|installed\|update\|remove --global` でユーザー単位（`~/.claude/settings.json`・`~/.codex/hooks.json`・`~/.cursor/hooks.json`・`~/.gemini/config/hooks.json`・`~/.copilot/hooks/agent-tooling.json`、Kilo は `~/.config/kilo/plugin/`）にも入れられる。グローバルのコマンド行は配置したファイルの絶対パス（Cursor は `~/.cursor/` 相対）。`distributable: false` はグローバルでは拒否 | グローバルの manifest・journal・backups はホームの外の状態ディレクトリに置き、プロジェクトの manifest と分ける。固有フックはホームに当てはまらない                                                                                                                                                                                                                                |
| 失敗したら素通しにするフック（`catalog.json` の `onError: pass`）は、ファイルが無くて起動できないときもツールを止めない形で登録する。`deny` のフックは変えない                                                                                                                                                                                                                                                                                              | Python はファイルが無いと 2 で終わり、多くのツールはこれを拒否とみなす。ファイルを消したりブランチを切り替えたりしただけで、全部のツールが止まっていた                                                                                                                                                                                                                            |

## このリポジトリ自身への適用（自己インストール）

`.claude/scripts/hooks_manager.py` / `hooks.yml` / sync・reflect は廃止した。このリポジトリも外部プロジェクトと同じ skill-tools 経路でフックを入れる（ドッグフーディング）。

- 入れるフックは端末ごとに選ぶ。git が管理するのはサンプル `.claude/skill-tools.hooks.example.yaml`（推奨のフック一覧つき）だけで、クローンした人はそれを `.claude/skill-tools.hooks.yaml`（gitignore）にコピーし、`hooks.install.<agent>` を必要に応じて編集する
- そのあとリポジトリ直下で `just hooks-install`。中身は `skill-tools hooks sync` で、一覧にあって未導入のフックを入れ、一覧から外したフックを消す（導入済みのフックの登録は書き換えない）。一覧を変えたら再実行する。ローカルの設定ファイルが無ければ、サンプルのコピーを案内して止まる。agent-tooling 側を変えたら `generate` のあと `just hooks-update`。確認は `just hooks-installed`
- サブモジュールも同じ形（各 `.claude/skill-tools.hooks.example.yaml` → `just sub-agent-hooks-install`。ローカルの設定が無いサブモジュールは飛ばす）。[repo-layout](./repo-layout.md#サブモジュールを単体で開く)
- ローカルの設定は `--config` で明示し、ルートに `skill-tools.yaml` は置かない。CWD の `skill-tools.yaml` は自動マージされ、直下で打つ全コマンドの source/index を変えてしまうため
- skill-tools はグローバル版ではなく `uv run --project tools/skill-tools` のリポジトリ同梱版を使う（版ずれ防止）
- 成果物（`.claude/hooks/` の配置物、`.skill-tools/`、登録ファイルの変更）はすべて gitignore。`.claude/hooks/` には「インストール先であり正本ではない」旨の `AGENTS.md` だけを残す
- Claude の登録先は `.claude/settings.json`。このリポジトリでは `.claude/.gitignore` の `*settings.json` で既に共有されていないため `settings.local.json` に分けない（外部利用者は `settings_file: local` を選べる）

旧構成からの移行手順（旧エントリの除去と `just hooks-install --overwrite`）は `.claude/hooks/AGENTS.md` に書いてある。

## グローバルインストール（全プロジェクトで効かせるフック）

プロジェクトをまたいで効かせたいフック（通知の `notify` など）は、リポジトリ直下で `--global` を付けて入れる。設定ファイル（`--config`）は要らず、source はこのクローンを指定する。

```sh
uv run --project tools/skill-tools skill-tools hooks install --global --source local --repo . --agent claude,codex,kilo,antigravity,copilot notify --dry-run
uv run --project tools/skill-tools skill-tools hooks install --global --source local --repo . --agent claude,codex,kilo,antigravity,copilot notify
uv run --project tools/skill-tools skill-tools hooks installed --global
```

- 配置先と登録ファイルは `~/.claude/hooks/` と `~/.claude/settings.json`、`~/.codex/hooks/` と `~/.codex/hooks.json`、`~/.gemini/config/hooks/` と `~/.gemini/config/hooks.json`、`~/.copilot/hooks/agent-tooling/` と `~/.copilot/hooks/agent-tooling.json`、`~/.config/kilo/plugin/`（登録なし）。agent-tooling 側を変えたら `generate` のあと `hooks update --global`
- 同じフックをプロジェクトとグローバルの両方に入れない（二重に発火し、skill-tools は検出しない）。`stop_alert` と `notify` は Claude の Stop で重なり、Kilo の `stop_alert` と `notify` も重なるので、どちらか一方にする
- `~/.claude/settings.json` は実行中の Claude Code も書き換える。競合すると skill-tools は何も書かずに終了コード `4` で止まるので、Claude Code を閉じてやり直す
- Codex は `hooks.json` を変えたら `/hooks` で再信頼する
- macOS の通知ヘルパーはエージェントごとに `just --justfile agent-compat/hooks/agent-tooling/justfile notify-helper-mac <claude|codex|kilo|antigravity|copilot>` でビルドし、初回だけ表示される `authorize` コマンドで通知を許可する
- `notify` は macOS の端末にだけ入れる。ほかの OS では通知を出さないのに、Antigravity は全フックが同期なので、モデル呼び出しやツール呼び出しのたびに 1 本 0.1〜0.3 秒待たされる。Antigravity では許可待ちを通知できない（許可を求めるイベントが無い）
- `agent_mailbox`（セッション開始時の依頼・返信のお知らせ）は端末ごとの設定が要る。入れただけでは何もせず、その端末で `agent-mailbox init` を実行して `~/.config/agent-mailbox/config.toml` を作ると動く（[tools/agent-mailbox](../../tools/agent-mailbox/README.md#セットアップ)）。設定はトークンを含むので、ほかの端末と同期しない
- グローバル設定を別の仕組み（例: dotfiles をミラーする同期スクリプト）でも管理しているなら、skill-tools で入れたあとに配置物と登録ファイルをそちらへ書き戻す。書き戻さないと、次の同期で消える

## フックを足す・変えるとき

1. `scenarios/<id>/hook.yaml` と、`agent-hook-kit` で書いた本体 `scenarios/<id>/body.py` を書く。一覧への登録は要らない（書き方は [agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md](../../agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md)、ビルドの契約は [agent-hook-kit/AGENTS.md](../../agent-compat/hooks/agent-hook-kit/AGENTS.md#ビルドの契約)）
2. `just --justfile agent-compat/hooks/agent-tooling/justfile generate` → `test`
3. このリポジトリで使うなら、新規 id は `.claude/skill-tools.hooks.yaml` の `hooks.install` に足して `just hooks-install`、既存フックの変更は `just hooks-update`。推奨にするならサンプル `.claude/skill-tools.hooks.example.yaml` にも足す
4. スキルがそのフックを前提にするなら、`SKILL.md` の `meta.requires_hooks` に概要を書く。フックが無いと主な手順を終えられないなら、`meta.needs_hooks` にも hook id だけを書く。書いたフックは skill-tools がスキルと一緒に入れる対象になる（[skill-meta-fields](./skill-meta-fields.md#必須の部品を書くneeds_skillsneeds_hooks)）

`.claude/hooks/` や各ツールの登録 JSON を直接編集しない。skill-tools は手編集を drift として検出し、update/remove を止める。

## 別のリポジトリで使うとき

| したいこと                                         | 入口                                                                                                                                                                                                                                                                   |
| -------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ここで配っているフックを入れる                     | `skill-tools hooks list` / `install`。`agent-hook-kit` は要らない                                                                                                                                                                                                      |
| そのリポジトリに固有のフックや、新しいフックを作る | `agent-hook-kit`。入れ方からコード例・登録までは [writing-agent-hooks](../../agent-compat/_plugin/agent-compat-tools/skills/writing-agent-hooks/SKILL.md) スキル、仕様の正本は [README](../../agent-compat/hooks/agent-hook-kit/README.md)。`agent-tooling` は使わない |
| 作ったフックをほかのリポジトリにも配る             | そのリポジトリの `registry/repo-hooks.yaml`（`init` が書く）を入口に、`skill-tools hooks install --source local --repo <パス>`                                                                                                                                         |

キットは AI-agent-compat の git タグ `agent-hook-kit-v<pyproject の版>` で配る。自動リリースは無く、タグは手で打つ（`tool-release.yml` は `tools/` だけが対象）。コミットのたびに patch が上がるので、タグの無い版もある。タグを打つ前に、手元のコミットから `git+file://` で入れて動くことを確かめ、README の導入例の版をそのタグに合わせる。

## 関連

- [skill-tools-contract](./skill-tools-contract.md) — `repo-hooks.yaml` / `catalog.json` を含む skill-tools の入力契約
- [repo-ssot-pattern](./repo-ssot-pattern.md) — 直下 SSOT + 生成の方針
- `tools/skill-tools/docs/hooks.md` — `hooks` サブコマンドの挙動・配置先既定（トランザクションは同フォルダの `safety.md`）
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/README.md` — `catalog.json` の形式
