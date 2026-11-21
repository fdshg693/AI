---
type: Plan
status: planning-research
---

## 実装ステータス

- [ ] [01-reproduce-and-design.md](01-reproduce-and-design.md) — 再現と境界の設計
- [ ] [02-implement-safety.md](02-implement-safety.md) — フックと版数更新の安全化
- [ ] [03-verify-and-document.md](03-verify-and-document.md) — 統合検証と運用更新

# pre-commit のステージ境界を安全にする

## 要件

- コミット元以外のリポジトリの index・作業ツリーを、フックによって意図せず変更しない。
- 対象マニフェストの未ステージ変更をコミットへ混入させず、失敗時にも利用者の変更を保持する。
- コミット元で必要な版数更新と、アンブレラの集約生成・検査を維持し、変更後の実行タイミングを明示する。
- 発端は `temp/repository-refactoring-review.md` の P0。現時点ではコード上のリスクであり、再現済みの障害ではない。

## 実装ステップ

1. [再現と設計](01-reproduce-and-design.md): 隔離 Git リポジトリで現行動作を確認し、安全な変更境界と集約処理を決める。
2. [安全化](02-implement-safety.md): 決めた契約をフック経路と版数更新に実装し、回帰テストを追加する。
3. [検証と運用](03-verify-and-document.md): 実フック経路と異常系を検証し、利用者向けの手順と規約を更新する。

## 主要な決定事項

- 実装前に再現結果と選択肢を記録する。コミット元に閉じた変更と親の集約生成の責任を分けるが、具体的な起動方法は既存の生成契約を調べて決める。
- 部分ステージは index ベースの更新と、混在時に変更前に停止する方法を比較する。どちらも index と作業ツリーの両方を保全することが条件。
- 他リポジトリの読み取り専用検査や、明示操作による集約処理まで一律に禁止しない。書き込みの対象と入力の鮮度をそれぞれ定義する。
- 作業開始前に本プランをレビューし、`uv run plans/snapshot_plan.py plans/precommit-staging-safety` で初版を凍結する。

## 変更/新規ファイル一覧

- `maintenance/scripts/repo_git.py`、`maintenance/scripts/precommit/`、`maintenance/scripts/release/bump_tool_versions.py` — 実行元の識別、処理の境界、版数更新。
- `maintenance/scripts/tests/` — 一時 Git リポジトリを用いた回帰テスト。
- `lefthook.yml`、`maintenance/lefthook/submodule.yml`、`maintenance/scripts/justfile` — 必要に応じてフックと明示的な集約処理を接続。
- `maintenance/docs/lefthook-automation.md`、`maintenance/docs/repo-layout.md`、関連するコミット手順 — 確定した運用に合わせて更新。

## ルール更新ポイント

既存の全リポジトリ集約、生成物のステージと2段階コミットの説明を、実装・検証後に実際の挙動に合わせる。新しい規約ファイルは作らない。

## 進め方

メインのエージェントが順に進め、各ステップを1レビュー単位で追跡する。調査結果で後続の対象ファイルと条件を更新してから実装する。
