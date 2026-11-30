---
type: Rough Plan
status: drafting
---

# skill-tools 改善シリーズ（全7本）の事後レビューで見つかった問題 ラフプラン

> skill-tools 改善シリーズ（docs-and-surface → project-registry → skill-versioning → fleet-ops → unmanaged-discovery → install-report → destination-simplify）の実装を事後に確認した結果。7本のプランは削除済み（実装は tools サブモジュールの `660dd9b`〜`b19afe9`）。テスト 627 件・ruff は通過している。あとで直すための記録で、行番号はレビュー時点（2026-11-28）のもの。

## 実装の問題（優先度順）

### 1. `sync-skills --locked` が lockfile とずれていても通る（skill-versioning）

- `skill_tools/install/lockfile.py:354-355`、`:371-373`。sync が残す（既に入っている）スキルは、lockfile と installPath が一致する項目しか見ていない。一致が無ければ何も報告しない。
- 例: lockfile は `.claude/skills/x`、実際は `.agents/skills/x`。lockfile が x を 2 target に記録しているのに片方しか入っていない。どちらも `--locked` が成功するが、直後の `installed-skills --check-lock` は差分を出す。
- これから入れるスキルは hash だけ比べ、target・`mode` の違いを見ない（計画どおりだが `docs/lockfile.md` に限界の記載が無い）。
- 方針案: `--locked` の検査を `--check-lock` と同じ比較ロジックに寄せる。

### 2. 一部の target だけ外すと `remove` イベントを数えすぎる（project-registry → report に波及）

- `skill_tools/cli/skills.py:491-496`、`:652-658`。追加の target への install は `reinstall` 扱いなのに、`remove-skills` で 1 target だけ外しても `remove` を記録する。2 target に入れて両方外すと install 1 に対し remove 2。
- 方針案: そのスコープの manifest からその canonical ID が消えたときだけ `remove`。それ以外は `reinstall` と対になる種類（または記録しない）。テストを足す。

### 3. Windows では `events.jsonl` の追記が原子的でない（project-registry）

- `skill_tools/projects/events.py:5`、`:162`。「`O_APPEND` で 1 行を 1 回の write なら混ざらない」は POSIX 前提。Windows の CRT は seek + WriteFile の 2 段階なので、同時実行で行が消える・壊れる。壊れた行は `read_events_lenient` が飛ばすので止まらないが、件数が黙って減る。
- 方針案: Windows では `FILE_APPEND_DATA` で開く、または `projects.lock` 相当の短いロックを取る。

### 4. 軽微

- **ホームの旧 manifest が台帳に載る**: `skill_tools/cli/recording.py:51-56`。`installed-skills` などをホームで実行するとホームが project として登録され、`projects/report.py:112-124` の `count_current` がそれを数える（`--all-projects` は飛ばしている）。
- **途中で例外が出ると台帳の最終確認時刻だけ更新されない**: `skill_tools/cli/__init__.py:198-206`（終了コード 0 のときだけ更新するため）。
- **`sync-skills --all-projects` が飛ばすスコープでも journal を復旧する**: `skill_tools/cli/skills.py:683-684`。設定を読む前に `recover_transaction` が走る。
- **adopt の判定でリンクの `.venv`/`node_modules` が `modified` になる**: `unmanaged.py` の `directory_hashes`。リンクの判定が除外ディレクトリの刈り込みより先で、`policy.keep(".venv")` が True を返す（既定パターン `.venv/` は末尾スラッシュ付きなので当たらない）。安全側だが、計画の「実行後に生じたファイルで modified にしない」に反する。
- **lockfile の運用上の限界**（直すか docs に書くかを決める）:
  - `mode` が入るが、`install_mode` はグローバル設定でマシンごとに変わる → マシン間で `differs mode`。
  - hash がバイト列そのものなので、CRLF で checkout された source では hash が変わる。
  - link 方式で共有ストアを更新しても、他プロジェクトの lockfile は書き直されない。

## ドキュメントの問題

- アンカー切れ（`docs/commands.md` にコマンド単位の見出しが無い）:
  - `tools/skill-tools/README.md:31` → `docs/commands.md#self-update`
  - `tools/skill-tools/docs/commands.md:97` → `#config-explain`（実体は `configuration.md` の `config explain` 節）
  - `tools/skill-tools/docs/projects.md:68` と `docs/safety.md:25` → `commands.md#status`
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md:91` が「既定表は skill-tools の README」のまま → `docs/hooks.md` へ（agent-compat は別サブモジュール）。
- `maintenance/docs/skill-tools-contract.md:16-25` の目的別コマンド表に `projects` の行が無い。
- `tools/skill-tools/docs/projects.md:48` は `events.jsonl` が読めないと `projects` が終了コード 2 で止まると書いているが、`projects` は `events.jsonl` を読まない。
- `docs/commands.md:118` の `sync-skills [...]` に `--update`/`--no-update`/`--locked`、`docs/hooks.md:58` の `hooks sync [...]` に `--update` が無い（本文にはある）。
- `docs/configuration.md` の「効かない組み合わせの警告」: どの target からも参照されない `skills.<id>.destinations.<t>` は警告ではなく、以前から `_parse_config` の `ConfigError`（終了コード 2）で止まる。docs にその旨を書く。
- report: `--all-projects` で link の entry を更新すると最初のプロジェクトだけが `update` を記録する。`updates` はリンクしているプロジェクトの数ではない、と docs に書く。

## 未決の判断

- `projects prune` でイベント記録を圧縮するか（project-registry の Step1 で Step3 へ先送りされ、判断されないまま圧縮は未実装）。
