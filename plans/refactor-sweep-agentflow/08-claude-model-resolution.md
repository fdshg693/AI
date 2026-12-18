---
type: Plan Step
status: ready
---

# Step 08: Claude コアが claude-sonnet-5-5 で動くようにし、確かめる

Step 1 の動作確認で、claude コアのエイリアス `sonnet` が退役した Sonnet 5 の旧 ID（`claude-sonnet-5`）に解決された（[findings](../../workflow/agentflow/dogfood/findings/20261218T045504Z-todo_runner-f36b.md)）。原因は claude-agent-sdk 0.2.134 に同梱の Claude Code 2.1.226。Step 2 の比較の前に直す。Step 1 のトリアージで足した STEP なので、Step 2 の前に処理する。

## やること

- claude-agent-sdk を最新（2026-12-18 時点で 0.2.199）に上げる。`workflow/agentflow/pyproject.toml` の `claude` extra の下限を上げ、アンブレラで `uv lock --upgrade-package claude-agent-sdk` する。同梱の Claude Code の版を `--version` で記録する。
- ローカルの `workflow/agentflow/config.toml`（gitignore）の `[models.sonnet].id` を `claude-sonnet-5-5` にする。`haiku`・`opus` も同じ理由で古い ID に解決されうるので、`registry/models.yaml` の daily/simple/complex の完全な ID にそろえるかをこの STEP で決める。
- agentflow のテストを流す（`uv run pytest workflow/agentflow/src -q`）。SDK の更新で claude コアの型やメッセージが変わっていないか確かめる。
- 確認の実行: `dogfood.py start --repo tools --runner main --model sonnet` で、Step 1 と同じ 1 ファイルの小さい書き換えを 1 回流し、`runs show` の MODEL と meta.json の `init_model` が `claude-sonnet-5-5` であることを確かめる。捨てて cleanup する（findings は書く）。
- 確かめられたら `registry/models.yaml` の `claude-sonnet-5-5` の claude surface の `how` を、SDK の版と解決先が分かる書き方に直す。

## 読むべきファイル

- `workflow/agentflow/src/agentflow/cores/claude/core.py` — SDK の呼び方（`model` の渡し方、`ResultMessage` の扱い）
- `workflow/agentflow/AGENTS.md` の「cores/claude」 — SDK に依存する振る舞いの記述
- `registry/models.yaml` の `claude-sonnet-5-5`・`retired` と `maintenance/docs/model-selection.md`（surface の書き方）
- claude-agent-sdk の CHANGELOG（0.2.134 → 最新）。破壊的変更の有無（claude-agent-sdk スキルで確かめる）

## 触るファイル

### 変更

- `workflow/agentflow/pyproject.toml` — `claude-agent-sdk` の下限
- `uv.lock` — SDK の更新
- `workflow/agentflow/config.toml`（gitignore。コミットしない） — `[models.sonnet].id`（と、決めたら haiku・opus）
- `workflow/agentflow/config.example.toml` — 完全な ID にする場合はひな形も合わせる
- `registry/models.yaml` — claude surface の `how`
- `workflow/agentflow/dogfood/findings/<run_id>.md` — 確認の実行

## 決定事項

| 決定                                          | 理由                                                                                                                                                                              |
| --------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| SDK の更新と ID の明示を両方行う              | SDK を上げるだけでは、同梱の Claude Code の版が次に古くなったとき同じことが起きる。ID を明示するだけでは、古い CLI のまま新しいモデルを指定できるかが分からない（ユーザーの選択） |
| 確認の実行は 1 ファイルの小さい書き換えにする | 見たいのは解決先のモデルだけ。費用は約 $0.2                                                                                                                                       |

- SDK の更新で claude コアのテストが落ちたら、直すのはこの STEP の範囲。大きければ止めてユーザーに相談する。
- `uv lock` は他のパッケージを上げない（`--upgrade-package` に絞る）。

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md` の「cores/claude」: 同梱の Claude Code の版とエイリアスの解決先の関係を 1 行足す（必要なら）

## 進め方

- **実行主体**: メインのエージェント。SDK の更新と設定は agentflow を使わずに行い、確認の 1 回だけ dogfood.py で流す。
- **TODO化**: 「SDK の更新とテスト」「config.toml の ID」「確認の実行と findings・cleanup」「models.yaml とコミット（workflow → アンブレラの 2 段階）」の 4 項目。
