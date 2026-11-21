---
type: Plan Step
status: planning-research
---

# 3. 統合検証と運用更新

## やること

実際のコミット経路を含む隔離テストで安全性と既存の生成・検査を確認し、確定した運用を既存文書へ反映する。

## 読むべきファイル

- `maintenance/scripts/tests/`、`lefthook.yml`、`maintenance/lefthook/submodule.yml` — 実行可能なテストと実フック経路。
- `maintenance/docs/lefthook-automation.md`、`maintenance/docs/repo-layout.md`、`maintenance/plugin/skills/committing/SKILL.md` — 変更が必要な運用記述。
- ステップ1の結果とステップ2の実装 — 比較対象と確定した起動条件。

## 触るファイル

- `maintenance/scripts/tests/` — 必要に応じ実フック経路の統合テストを追加。
- `maintenance/docs/lefthook-automation.md`、`maintenance/docs/repo-layout.md` — 入力と書き込みの範囲、集約生成の実行時点と復旧手順。
- `maintenance/plugin/skills/committing/SKILL.md` 等の関連手順 — 既存説明と実挙動が異なる場合に更新。frontmatter を変更する場合は版数規約に従う。

## 決定事項・注意点

- 一時リポジトリでアンブレラと各サブモジュールからコミットし、他リポジトリの index・作業ツリーが変わらないことを前後比較する。部分 stage、削除、並行実行、Git 一時 index、エラー後の再実行を含める。
- 正常系では必要な版数更新が一度だけ入り、index 内の手動版上げを尊重することを確認する。未ステージだけの版上げは区別して混入や誤判定がないことを検証する。集約生成物とチェックの実行時点、および入力が親の対象 gitlink と一致するための契約も確認する。既存テストと変更範囲に対応する検査を実行する。
- 安全検査の失敗時に、後続タスクや並列ジョブが先に書き込みを行わないことを実フック経路で確認する。
- macOS と Windows で差が生じる Git・パス・ロックの挙動を確認する。実行できない環境は未検証として明記し、再現手順を残す。
- サブモジュール内のファイルを変更する必要が生じた場合は、作業前に状態とブランチを確認し、リポジトリの2段階コミット規約に従う。

## ルール更新ポイント

全リポジトリ集約の現行説明、生成物のステージ責任、失敗時の対処、明示操作が必要な場面を既存文書に反映し、矛盾する記述を検索する。

## 進め方

メインのエージェントが検証と文書更新を1レビュー単位で実施し、結果と未検証事項を完了記録に残す。
