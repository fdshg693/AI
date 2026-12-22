---
type: Plan Step
status: implementing-done
---

# Step 01: 前提を実測で確かめる

## やること

後のステップの設計を左右する前提を実測し、結果で Step 02〜04 の本文を更新する。使い捨てのスクリプトと出力は `temp/auto-refactor-research/` に置く。

## 調査観点

### A. Sonnet 5.6 が使えるか

- `registry/models.yaml` にあるのは `claude-sonnet-5-5` まで。`maintenance/docs/model-selection.md` の手順で `claude-sonnet-5-6` を評価し、登録する。5.5 を退役扱いにするかは、既存の参照への影響を見て別に決める。
- ロックされている claude-agent-sdk 0.2.199（同梱の Claude Code は 2.1.352）で、完全な ID を指定して動くか。`result.json` の `model` が 5.6 になることを確かめる。動かなければ SDK の更新を先にする。

### B. クローンで全体を検査できるか

- メインのチェックアウトの未 push のコミットを含めて、アンブレラと 9 サブモジュールをローカルから clone できるか。サブモジュールの URL は GitHub を指すので、ローカルのパスに差し替える。git は既定でローカルからのサブモジュール clone を拒むので、そのコマンドにだけ `protocol.file.allow=always` を付けるか、個別に clone する。
- クローンの中で `uv sync --all-packages --locked`、TS/JS の依存の導入、`just analyze`、`workspace-test` が動くか。所要時間、gitignore された設定が無くて落ちるテスト、結果が揺れるテストを記録する。
- editable インストールとコンソールスクリプトがクローンの中を指すこと。

### C. テストで守られている範囲

- `workspace-test` が流すのは uv workspace のメンバーと `maintenance/scripts` だけ。`skills/`・`infra/`・`templates/`・`agent-compat/`・`site/` のメンバー外のテストを、ディレクトリごとの起動方法とともに一覧にする。
- 複雑度の指摘がある関数（2026-12-23 時点で lizard 404 件）のうち、テストが実行しているものの割合を coverage で測る。
- わざと入れた不具合をテストが検出するかを調べる手段を選ぶ。既存ツールと、対象関数だけを変える小さな自作を比べる。

### D. 設計の改善を任せられるか

過去の 26 実行（[model-comparison](../../workflow/agentflow/dogfood/model-comparison.md)）は、書き換え方を目標文に書き切った作業の結果で、設計を任せた場合は測っていない。

- 3 パッケージほどを選び、読み取り専用で設計の問題を挙げさせる。根拠の正しさ、直す価値、同じ対象で 2 回聞いたときの一致をメインが読んで採点する。
- 使えた候補から 2 件を、仕様 → 実装 → 別セッションのレビューまで手動で通す。見落としと手直しの種類を記録する。
- 関数やモジュールを移すと、テストの import 先や `monkeypatch`・`patch` の差し替え先も変わりうる。テストの変更禁止とぶつかる候補がどれくらいあるかを数える。

### E. 大量に回すときの制約

- 役割ごとの 1 呼び出しの費用・時間・ターン数。過去の実測（Sonnet 5.5、機械的な書き換え）は 1 反復平均 $0.081 だが、今回は呼び出し回数も読む量も増えるので使い回さない。
- サブスクリプションの利用上限に達したとき、`AgentResult` の `status`・`terminal_reason`・`errors` に何が入るか。今の claude コアが見ていない SDK の `RateLimitEvent`・`AssistantMessage.error` と、例外（`run_agent` は再送出する）も調べる。待って再開すべき失敗と、本当の失敗を見分けられるか。わざと上限に達する必要はなく、SDK の型・過去のログ・ドキュメントから調べ、確認できなければ「未確認」と残す。
- リポジトリごとに並行させた場合の負荷。

## 読むべきファイル

- `workflow/agentflow/src/agentflow/common/`（`config.py`・`run.py`・`run_record.py`）と `cores/claude/core.py` — 部品として呼べる範囲
- `workflow/.claude/skills/agentflow-dogfood/`（`SKILL.md`・`references/task-ideas.md`・`scripts/dogfood.py`） — 既知の落とし穴
- `maintenance/scripts/check/run_workspace_tests.py`、`maintenance/scripts/analysis/`、`.github/workflows/umbrella-check.yml` — 検査の範囲
- `maintenance/docs/model-selection.md` — 登録の手順

## 触るファイル

- `registry/models.yaml`（変更）
- `workflow/agentflow/pyproject.toml`・`uv.lock`（変更。SDK の更新が要る場合だけ）
- `plans/auto-refactor/progress/01-research-results.md`（新規）
- `plans/auto-refactor/02-workspace-and-gate.md`〜`04-dogfood.md`（変更） — 結果の反映

## 決定事項・注意点

- B が成り立たなければ、対象をサブモジュール単位に狭める案へ切り替え、概要の決定事項を書き直す。
- D で使える候補がほとんど出なければ、設計の候補の見つけ方を変えてからもう一度だけ試す。それでも駄目ならユーザーに結果を示し、モデルか範囲を相談する。
- 途中結果で終わらせず、観点ごとに「確かめた」「否定された」「未確認」を書く。

## 調査結果

詳細は [progress/01-research-results.md](progress/01-research-results.md)。

- **A. 確かめた**: 今の SDK（0.2.199）のまま `claude-sonnet-5-6` が動く。`registry/models.yaml` に登録した。5.5 は退役させていない。
- **B. 確かめた**: 未 push のコミットを含むクローンが約 3 秒、依存の導入が約 20 秒、解析が 19 秒、全テストが並列で約 1〜1.5 分。テストどうしが一時フォルダを共有するので、`TMPDIR` をグループごとに分ける必要がある。
- **C. 確かめた**: `workspace-test` の外にテストが 20 か所余りある。複雑度の指摘がある Python の関数 363 件のうち、行の 8 割以上をテストが通るのは 202 件（56%）、まったく通らないのは 112 件（31%）で、多くは `skills/`・`templates/`・`maintenance/`。不具合を入れる検査は、関数単位の自作を採る。
- **D. 確かめた（少数）**: 3 パッケージ・2 回ずつで、重複を除き 11 件。8 件は使える。2 件を最後まで通し、どちらも手直しなしで採用できた。テストの変更が要る候補は 0 件。
- **E. 一部未確認**: 設計の候補 1 件は仕様・実装・レビューで約 $0.55、`scout` は 1 回約 $0.35。利用上限・過負荷・認証切れは見分けられる（ローカルの模擬 API で確認。本物の上限では未確認）。

## 進め方

A・E はメイン。B・C の実測は並行で進められる。D の採点はメインが行い、実行した側の自己評価は使わない。観点ごとに 1 つの TODO。
