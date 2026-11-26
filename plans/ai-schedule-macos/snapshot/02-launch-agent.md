---
type: Plan Step
status: planning-research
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

## 決定事項・注意点

- `daily` は時・分、`weekly` は時・分に曜日を足し、指定曜日ごとのカレンダー条件を作る。曜日は既存の大小文字許容を維持して重複をまとめる。日曜と土曜をテストに含める。`interval` は分から秒へ変換する。即時起動や終了後の自動再起動は設定しない。
- ラベルと plist 名は専用の接頭辞と元のジョブ名のハッシュで安定させる。設定 YAML のパスは識別子に含めない。元の名前は引数から復元し、ラベル・ファイル名・引数の管理形式の一致を確認する。管理対象らしい破損 plist、シンボリックリンクや、同じラベルを持つ管理外サービスとの衝突は報告して保護する。ロード済みサービスはラベルと plist の一致に加え、01 で確認した方法で登録元を検証する。帰属を確認できない場合は解除や上書きを行わず、エラーにする。
- ユーザーの `~/Library/LaunchAgents` に永続 plist を置き、GUI ドメインのサービスを照会する。plist が残っていて未ロードのジョブは修復可能な状態として扱う。候補の収集にドメイン全体の表示テキストのパースを使わない。plist が手動削除されたままサービスが残った場合の確認・復旧は 04 で案内する。
- Python は現在の環境で使っている実行ファイルの絶対パスを保持し、venv のリンクを解決して起動元を変えない。既存の Windows 登録と同じモジュール実行入口に、絶対 YAML パスとジョブ名を個別の引数で渡す。子コマンドの `cwd` は `run` に委ねる。環境変数はシェルから複製せず、OS 標準の PATH を前提とし、追加ツールは絶対パスで設定する。
- 標準出力・標準エラーはユーザーの `~/Library/Logs/ai-schedule/` にジョブ別で保存する。ログディレクトリは実際の登録前に準備し、ジョブ解除後も調査用にログを残す。
- 実同期を同一ユーザー内で直列化し、管理対象の再照会から変更までを保護する。全有効ジョブの plist を変更前に生成・検証し、引数や plist で表現できない制御文字や範囲外の周期は対象ジョブ名付きのエラーにする。生成内容が一致する管理下のロード済みジョブは再ロードしない。更新は新 plist を検証してから旧サービスを解除し、ファイルを原子的に置き換えてロードする。ロードに失敗した場合は plist を残して失敗箇所を返し、再同期で登録を試みる。削除は解除成功または確認済みの未ロードに限って plist を消す。
- テストでは空白・日本語・先頭ハイフン付きの名前、plist のエスケープ、同名の再同期、設定パス変更、未ロード、解除失敗、登録失敗後の再試行、全件検証での書き込み防止、同じラベルで登録元が異なるサービスの保護を確認する。外部コマンドとホームを差し替え、通常の自動テストでサービスを変更しない。

## ルール更新ポイント

04 で永続 plist とログの場所、対象を絞る所有判定、未ロード時の復旧方法を `workflow/schedule/ai-schedule/AGENTS.md` と README に反映する。

## 進め方

メインの実装担当が「plist 生成と管理対象の判定」「照会・同期の失敗回復」の順に TODO 化し、各操作を自動テストで確認してから 03 に進む。
