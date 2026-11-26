---
type: Plan Step
status: implementing-done
---

# 02 macOS の登録・照会・削除を実装する

## やること

01 の調査結果に従い、管理下のジョブを LaunchAgent として生成、登録、照会、更新、削除する処理を追加する。途中で失敗した状態から、同じ YAML で再試行できるようにする。

## 読むべきファイル・実行推奨Grep

- **優先度 高**。[`windows_task.py`](../../workflow/schedule/ai-schedule/ai_schedule/windows_task.py) と [`config.py`](../../workflow/schedule/ai-schedule/ai_schedule/config.py) で、OS アダプターの境界、周期とジョブ名の許容範囲、Python パスの扱いを確認する。推奨検索は `rg -n 'build_run_command|VALID_DAYS|_check_fields|_check_job' workflow/schedule/ai-schedule`。
- **優先度 高**。[`cli.py`](../../workflow/schedule/ai-schedule/ai_schedule/cli.py) と [`runner.py`](../../workflow/schedule/ai-schedule/ai_schedule/runner.py) で、引数境界、タイムアウトと子プロセスの扱いを確認する。
- **優先度 中**。[01 の調査結果](01-research-launchd.md) と [Windows の登録テスト](../../workflow/schedule/ai-schedule/tests/test_windows_task.py) で、確認済みの OS 挙動と外部コマンドの差し替え方を確認する。

## 触るファイル

- 新規 `workflow/schedule/ai-schedule/ai_schedule/macos_launch_agent.py` に plist の生成、管理対象の判定、`launchctl` とのやり取りを置く。
- 新規 `workflow/schedule/ai-schedule/tests/test_macos_launch_agent.py` で plist 内容、ライフサイクル、失敗時の再同期を検証する。
- `workflow/schedule/ai-schedule/ai_schedule/runner.py` と `workflow/schedule/ai-schedule/tests/test_runner.py` に LaunchAgent 向けの SIGTERM 時の終了処理とテストを追加する。

## 決定事項・注意点

- `daily` は時・分、`weekly` は時・分に曜日を足し、指定曜日ごとのカレンダー条件を作る。曜日は日曜 0 から土曜 6 に変換し、既存の大小文字許容を維持して重複をまとめる。日曜と土曜をテストに含める。`interval` は分から秒へ変換し、Apple の公開実装に合わせて最大 4,294,967,295 秒を上限とする。即時起動や終了後の自動再起動は設定しない。
- ラベルと plist 名は専用の接頭辞と元のジョブ名のハッシュで安定させる。設定 YAML のパスは識別子に含めない。元の名前は引数から復元し、ラベル・ファイル名・引数の管理形式の一致を確認する。管理対象らしい破損 plist、シンボリックリンクや、同じラベルを持つ管理外サービスとの衝突は報告して保護する。ロード済みサービスは、対象ラベルに対する `print gui/<uid>/<label>` のサービス直下にある単一の `path` が、検証した plist の正規化済み絶対パスと一致することを確認する。plist 自体のシンボリックリンクはパス比較前に拒否する。`path` は登録元の場所を示し、現在のファイル内容がロード済みである証拠にはならない。パスの不一致、欠落、重複、認識できない書式では変更を止める。
- ユーザーの `~/Library/LaunchAgents` に永続 plist を置き、GUI ドメインのサービスを照会する。先に `print gui/<uid>` の成功を確認し、サービス照会の終了コード 113 だけを不在として扱う。112 や権限・通信その他の失敗、タイムアウトはエラーにする。plist が残っていて未ロードのジョブは修復候補にする。終了コード 5 は外部の無効化、衝突、plist 権限不備を区別できないため、操作とエラーを返す。同期から `enable`・`disable` は呼ばない。候補の収集にドメイン全体の表示テキストのパースを使わない。plist が手動削除されたままサービスが残った場合の確認・復旧は 04 で案内する。
- Python は現在の環境で使っている実行ファイルの絶対パスを保持し、venv のリンクを解決して起動元を変えない。既存の Windows 登録と同じモジュール実行入口に、絶対 YAML パスとジョブ名を個別の引数で渡す。子コマンドの `cwd` は `run` に委ねる。環境変数は同期元のシェルからコピーしない。PATH の既定値は `/usr/bin:/bin:/usr/sbin:/sbin` とし、追加ツールは絶対パスで設定する。サービス照会のデバッグ出力には環境変数が含まれるため、利用者へのエラーやログには必要な項目だけを出す。
- 標準出力・標準エラーはユーザーの `~/Library/Logs/ai-schedule/` にジョブ別で保存する。ログディレクトリは実際の登録前に準備し、ジョブ解除後も調査用にログを残す。
- 実同期を同一ユーザー内で直列化し、管理対象の再照会から変更までを保護する。全有効ジョブの plist を変更前に生成・検証し、引数や plist で表現できない制御文字や範囲外の周期は対象ジョブ名付きのエラーにする。生成内容が一致する管理下のロード済みジョブは再ロードしない。更新は新 plist を検証してから旧サービスを解除し、ファイルを原子的に置き換えてロードする。ロードに失敗した場合は plist を残して失敗箇所を返し、再同期で登録を試みる。更新・削除とも、サービス対象の `bootout` 後はサービス照会が 113 になるまで期限付きで待ち、停止が確認できてから plist を置き換え・削除する。既に消えた可能性を示す `bootout` の 3 は、サービスと GUI ドメインの再照会で確認する。期限超過や照会失敗時は plist を維持し、再同期で復旧できるようにする。
- LaunchAgent 経由でだけ SIGTERM を処理する。子プロセスは別セッションのまま起動し、SIGTERM を受けたら子のプロセスグループを終了し、子を回収してからエージェントを終了する。起動と SIGTERM の競合で子を残さず、信号ハンドラーの適用範囲をランナー呼び出しに限定する。既存のタイムアウト結果と手動実行・Windows・共通ランナーの他の呼び出し元の動作を維持する。
- テストでは空白・日本語・先頭ハイフン付きの名前、plist のエスケープ、同名の再同期、設定パス変更、未ロード、解除失敗、登録失敗後の再試行、全件検証での書き込み防止、同じラベルで登録元が異なるサービスの保護、GUI ドメイン不在と照会失敗、停止中の待機と期限切れ、SIGTERM での子孫の終了を確認する。外部コマンドとホームを差し替え、通常の自動テストでサービスを変更しない。

## ルール更新ポイント

04 で永続 plist とログの場所、対象を絞る所有判定、未ロード時の復旧方法を `workflow/schedule/ai-schedule/AGENTS.md` と README に反映する。

## 進め方

メインの実装担当が「plist 生成と管理対象の判定」「照会・同期の失敗回復」の順に TODO 化し、各操作を自動テストで確認してから 03 に進む。

## 計画との差分

01 で確認したサービスの終了コードと登録元の判定を採用し、SIGTERM 処理と `bootout` 後の待機を追加した。

02 では Apple の公開実装に合わせて周期の上限を決め、03 にアダプターの呼び出し方を記載した。[実装と検証の記録](progress/02-implementation-notes.md)
