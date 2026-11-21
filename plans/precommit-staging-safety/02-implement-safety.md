---
type: Plan Step
status: planning-research
---

# 2. フックと版数更新の安全化

## やること

ステップ1で確定した実行元ごとの書き込み境界と部分ステージの保護を実装し、回帰テストを追加する。

## 読むべきファイル

- `maintenance/scripts/repo_git.py`、`maintenance/scripts/precommit/__main__.py`、`maintenance/scripts/release/bump_tool_versions.py` — index の扱い、タスク選択、版数更新の流れ。
- `maintenance/scripts/tests/test_repo_git.py`、`maintenance/scripts/tests/test_bump_tool_versions.py` — 現行の契約とテスト構造。
- `lefthook.yml`、`maintenance/lefthook/submodule.yml`、`maintenance/scripts/justfile` — 実行元、並列ジョブ、手動呼び出し。
- `maintenance/docs/lefthook-automation.md`、`maintenance/docs/repo-layout.md` — 既存の生成・2段階コミット契約。

## 触るファイル

- `maintenance/scripts/repo_git.py`、`maintenance/scripts/precommit/__main__.py`、`maintenance/scripts/release/bump_tool_versions.py` — ステップ1で決めた境界と保護を実装。
- `maintenance/scripts/tests/test_repo_git.py`、`maintenance/scripts/tests/test_bump_tool_versions.py`、必要な統合テスト — index、作業ツリー、失敗時の保全を検証。
- 必要に応じて `lefthook.yml`、`maintenance/lefthook/submodule.yml`、`maintenance/scripts/justfile` — 起動元と集約生成を接続。

## 決定事項・注意点

- ステップ1の決定をこの節に反映してから着手する。共有ヘルパーには全リポジトリ集約が必要な利用者もあるため、呼び出し元を確認し用途別に契約を分ける。
- 版数の判定に index と作業ツリーのどちらを用いるかを明確にし、手動版上げ・新規ファイル・削除・一時 index を扱う。未ステージ変更を丸ごと `git add` しない。
- 並行実行や途中失敗を含め、変更前の検査と書き込みの間の競合を扱い、曖昧な場合は変更せず理由と回復方法を示す。
- 他の fix、formatter、生成処理や lefthook の `stage_fixed` による巻き込みも対象として棚卸しし、テストで確認する。

## ルール更新ポイント

変更後の契約とコマンドはステップ3で既存文書に反映する。コマンド自体を増やす場合は `maintenance/scripts/justfile` に接続する。

## 進め方

メインのエージェントが境界の実装と対応する回帰テストを1レビュー単位で進める。
