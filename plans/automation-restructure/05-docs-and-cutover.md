---
type: Plan Step
status: implementing-done
---

# 05 文書・ワークスペースを更新し、新しい構成で再登録する

## やること

- 残った `workflow/schedule/`（`AGENTS.md`・`CLAUDE.md`）を削除し、関係の説明を `workflow/README.md` と `workflow/automation/README.md` に移す。
- 構成の案内・ローカル設定の登録・規約の例を新しいパスに直す。
- 移行手順を `workflow/automation/README.md` に書く: 01 の控えから `timer.yaml`・`github-issue.yaml`・`issue-to-pr/config.toml`・`.env` を作る対応表、`state.db` と `logs/` の移動先、旧識別子が残っていないことの確認、再登録、戻し方。
- macOS で移行手順を実行し、確認する。
  1. `automation issue poll` を手動で 1 周期実行し、既存の試行済み ISSUE がスキップされること。
  2. 引数を表示する route でテスト ISSUE のリポジトリ・番号・ラベルがログに出ること。
  3. route を issue-to-pr に切り替え、テスト用リポジトリで PR 作成と ISSUE 返信まで通ること。
  4. `automation timer sync --dry-run`・`sync`・`list` で登録し、LaunchAgent から監視ジョブが発火すること。
- Windows 実機の確認項目を 1 つの節にまとめる。旧プラン 2 つの 04 に残っていた確認項目（引数の受け渡し、終了コード 23・124、`\Automation\` 配下だけを削除すること）を新しい構成の言葉で書き直す。実機で確認できなかった場合は未確認として記録する。
- 旧プラン 2 つの 04 に、残りの確認項目を本プランへ引き継いだことを書く。

## 読むべきファイル

優先度高（移行手順の元にするため）:

- `workflow/automation/README.md`（旧 ai-schedule の README）の移行・復旧・実機確認の節
- 旧 `issue-agent/README.md` の「既存の監視を切り替える」「旧版へ戻す」「GitHub テスト用リポジトリで確認する」（03・04 で移した内容）
- `plans/schedule-trigger-runner/04-migration.md`・`plans/ai-schedule-macos/04-operation-and-verification.md` — 未完了の確認項目

優先度中:

- `registry/local-configs.yaml` — 登録の書式
- `workflow/docs/coding-conventions.md` の 20 行目付近と 142 行目付近

実行推奨 Grep:

- `rg -n "schedule/ai-schedule|schedule/issue-agent|ai-schedule|issue-agent|ai_schedule|issue_agent|AI-Schedule" /Users/seiwan/C/AI --glob '!**/.venv/**' --glob '!plans/**' --glob '!*.lock'` — 0 件になるまで直す（作業ブランチ名 `issue-agent/issue-<N>` と `refs/issue-agent/` は除く）

## 触るファイル

- `workflow/schedule/AGENTS.md`・`CLAUDE.md`（削除）
- `workflow/README.md`（変更）— 「エージェントの自動実行」節と mermaid を目標の構成に
- `workflow/automation/README.md`（変更）— 移行手順、Windows 実機の確認項目
- `workflow/docs/coding-conventions.md`（変更）— 設定ファイルの例と例外
- `workflow/claude-docker/README.md`（変更）— issue-to-pr の運用確認へのリンク
- `registry/local-configs.yaml`（変更）— `workflow/issue-to-pr/config.toml`、`workflow/automation/config/{timer,github-issue}.yaml`
- アンブレラの `pyproject.toml`・`uv.lock`（確認）— 01・04 の変更が反映済みで `uv sync --locked` が通ること
- `plans/schedule-trigger-runner/04-migration.md`・`plans/ai-schedule-macos/04-operation-and-verification.md`（変更）— 引継ぎ先を書く
- ローカル（Git 管理外）: `workflow/automation/config/*.yaml`、`workflow/automation/data/`、`workflow/issue-to-pr/config.toml`・`.env`

## 決定事項

- `state.db` と `logs/` は `workflow/automation/data/` に移す。スキーマは変えないので、ファイルをコピーするだけで試行履歴を引き継げる。旧 `log_file` カラムの絶対パスは旧ログを指したままになるため、旧ログは消さずに残すか、移動するなら手順に書く。
- 旧識別子の確認: macOS は `launchctl print gui/$(id -u)` と `~/Library/LaunchAgents/` に `com.fdshg693.ai-schedule.` が残っていないこと、Windows は `\AI-Schedule\` フォルダが空であることを確かめる。残っていたら、旧 README の復旧手順（`bootout` / `schtasks /Delete`）で手動削除する。
- 戻し方は「新構成の全ジョブを無効にして sync → 旧リビジョンを checkout → 控えた設定と最新の `state.db` を戻す → 旧 `ai-schedule sync`」とする。`state.db` は切替後の試行も含む最新のものを使い、控えで上書きしない。
- 本プランの完了をもって旧プラン 2 つの 04 も完了扱いにし、それぞれの完了記録を書いてから削除する（plan-execution の後片付けに従う）。

## ルール更新ポイント

- `workflow/README.md`: 「AI コーディングツールの CLI ラッパー」と並ぶ節として「トリガーとアクション」を置き、automation と issue-to-pr を載せる。
- `workflow/docs/coding-conventions.md`: 設定ファイルの例を `issue-to-pr/config.toml` に、YAML の例外を `automation` に直す。

## 進め方

メインのエージェントが文書の更新と macOS での確認を進める。Windows 実機の確認はユーザーに依頼し、結果を `workflow/automation/README.md` と本プランの progress に記録する。TODO は「文書・登録の更新」「移行手順の作成」「macOS での切替と確認」「Windows の確認依頼と記録」「旧プランの引継ぎ」の 5 つ。

## 実行中に判明した変更

- 01 の時点で稼働中の登録がなく控えもないため、移行手順の「控えから作る」は旧ファイルとの対応表として書いた。
- 文書・登録の更新、移行手順の作成、旧プランへの引継ぎの記入は済み。アンブレラの `README.md`・`README_EN.md` の `workflow/schedule/` へのリンクも直した。
- macOS での切替と確認、Windows の確認依頼は、ユーザーの判断で行わずに完了扱いにした（2026-11-30）。手順と「未実施」「未確認」の状態は `workflow/automation/README.md` に残した。`infra/agent-log-archive` の旧 `ai-schedule` 手順も直した。詳細は [progress](progress/05-docs-and-cutover.md)。
