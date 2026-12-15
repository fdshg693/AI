---
type: Plan Step
status: implementing-done
---

# Step 7: この環境へ適用する

> [00-overview.md](00-overview.md) の続き。01〜06 のコミットとポインタ更新が済んでから行う。

## やること

1. **CLI**: skill-tools・agentflow を editable のまま入れ直し、`skill-tools --version` と `uv tool list` の版を揃える。
2. **スキル**: `skill-tools update-skills --all-projects --dry-run` を見てから、`--dry-run` を外して実行する。グローバルの `skill-tools-cli`、`~/C/flow` の `claude-logs-investigate`、`~/C/ai_bot-wt/wt1` の `agentflow-cli` などが対象。
3. **フック**: アンブレラは `just hooks-update`、サブモジュールは `just sub-agent-hooks-update`、グローバルは `skill-tools hooks update --global`。それぞれ先に `--dry-run` を付けて見る。
4. **確認**: `skill-tools status --all-projects` で、下の「触らないもの」以外が `up-to-date` になっていることを確かめる。
5. **FB の動作確認**: 入れ直した CLI で `skill-tools fb list` が動くことを確かめる。作業中に新しく書かれた FB があれば内容を読み、今回の変更で直ったものだけ `fb resolve` する。

## 読むべきファイル

**今の状態を確認するため（優先度: 高）**

- 実行: `skill-tools status --all-projects`、`skill-tools projects list`、`uv tool list`
- 読む: `registry/repo-tools.yaml` の `skill-tools`・`agentflow` の `install`
- 読む: `justfile` の `hooks-update`・`sub-agent-hooks-update`

**フックの更新の前提を確認するため（優先度: 中）**

- 読む: `maintenance/docs/hook-distribution.md` の「このリポジトリ自身への適用」

## 触るファイル

リポジトリのファイルは変えない。変わるのは gitignore 済みのローカルの状態だけ。

- `~/.local/share/uv/tools/` の skill-tools・agentflow
- 各プロジェクトとホームの、管理下のスキル・フック・`.skill-tools/manifest.json`

## 決定事項・注意点／落とし穴

- **`self-update` は使わない**。この環境の skill-tools は editable で入っていて、作業ツリーのコードがそのまま動く。`self-update` は何もせずに終わる。入れ直すのは、`uv tool list` に残った古い版（0.14.1）を直すためだけ。
- 入れ直しは `repo-tools.yaml` の `install` と同じコマンドに `--force` を付け、アンブレラのルートで実行する。agentflow は `[claude]` の extra を落とさない。
- `--force` で drift を上書きしない。手で編集されたスキル・フックで止まったら、差分を見せてユーザーに確かめる。
- **触らないもの**:
  - `~/C/ai_bot` の `web-lookup`・`writing-rules`（`source-mismatch`）。再編前の canonical ID で記録されていて、`update-skills` では移せない。`remove-skills` してから新しい ID で入れ直す必要があり、別プロジェクトの中身が変わるので、ユーザーに確かめてから行う。
  - `/tmp/claude-1000/...` の検証用プロジェクト。別のセッションの一時フォルダなので更新の対象から外れても構わない。消えた後に `projects prune` で台帳から外れる。
- フックはこのセッション自身も使っている。更新の後、新しいセッションで動くことを確かめる。
- `status` の数は着手時に取り直す（2026-12-16 の時点では `outdated` 15、`source-mismatch` 2）。

## ルール更新ポイント

- なし

## 進め方

- **実行主体**: メイン。`--dry-run` の結果をユーザーに見せてから適用する。
- **TODO化**: (1) CLI、(2) スキルとフック、の 2 TODO。完了記録は `progress/99-completion.md` に書く。

## 実行中に判明した変更

- フックは `just hooks-update`・`just sub-agent-hooks-update`・`--global` ではなく `skill-tools hooks update --all-projects` 1 回で更新した。`sub-agent-hooks-update` は設定ファイルの無いサブモジュール 5 つを飛ばすため。`~/C/ai_bot` の `web-lookup` は `missing` になっていた。詳細と完了記録は [progress/99-completion.md](progress/99-completion.md)。
