# Step 5 文書・ワークスペースの更新と切替

## 計画との差分

- 01 の時点で稼働中の登録も控えもなかったため、移行手順は旧ファイルとの対応表として書いた（`workflow/automation/README.md` の「移行」）。
- macOS での切替と確認（手動 poll、`tool:echo` のテスト ISSUE、issue-to-pr での PR 作成、LaunchAgent への登録と発火）と Windows 実機の確認は、ユーザーの判断で行っていない（2026-11-30、文書だけで完了扱いにする指示）。確認手順は `workflow/automation/README.md` の「macOS での確認手順」「Windows 実機の確認項目」に残し、状態を「未実施」「未確認」と書いた。結果の記録先は、プランの progress から README のその節に変えた（プランは完了後に削除するため）。
- issue-to-pr が作業対象にできるのは `workflow/` かアンブレラの checkout だけなので、別のテスト用リポジトリでは確認できないことが分かった（確認するなら `fdshg693/AI-workflow` か `fdshg693/AI` が対象になる）。
- 旧名の grep で `infra/agent-log-archive`（README・`schedule/job.example.yaml`・`schedule/upload.ps1`）に旧 `ai-schedule` の手順が残っていたため、`automation timer` と `command` 形式に直した。見本は `automation.triggers.timer.config.load_config` で読み込めることを確認した。

## 完了記録

- 完了範囲: 01〜04 の構成変更と、05 の文書・ワークスペース・ローカル設定登録の更新、移行手順・戻し方の作成、旧プラン 2 つ（schedule-trigger-runner・ai-schedule-macos）の 04 への引継ぎ。
- 検証: アンブレラのルートで `uv sync --locked` が通り、`uv run --locked pytest workflow/automation/tests workflow/issue-to-pr/tests` は 270 件成功・1 件スキップ。旧名の grep（`ai-schedule|issue-agent|ai_schedule|issue_agent|AI-Schedule`）は、移行手順の旧名・作業ブランチ名 `issue-agent/issue-<N>`・旧 DB との互換テスト・無関係な外部文書を除いて 0 件。
- 未実施: macOS・Windows の実機確認（上の差分のとおり、README に手順と状態を残した）。
