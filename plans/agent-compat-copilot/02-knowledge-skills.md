---
type: Plan Step
status: implementing-done
---

# Step 2: 知識スキル `copilot-hooks`・`copilot-logs` を書く

> [00-overview.md](00-overview.md) の続き。01 の調査結果に依存する。

## やること

01 の結果を正本の知識スキルにする。`copilot-hooks`（登録場所・書式・イベント・入出力・ホスト差）と `copilot-logs`（所在・保存系統・レコード構造・プロジェクトとの対応・安全な読み方・秘密情報・トークンの数え方）を `skills/plugins/ai-tools-knowledge/skills/` に足す。`skills` サブモジュールの中だけで完結させる（agent-compat 側の `docs/differences/copilot.md`・`REFERENCES.md` は 03 でまとめて直す）。

## 読むべきファイル

- 書式の手本（優先）: `skills/plugins/ai-tools-knowledge/skills/codex-hooks/SKILL.md`、`cursor-logs/SKILL.md`・`codex-logs/SKILL.md`
- スキルの書き方: `skills/plugins/cc-knowledge/skills/writing-skill/SKILL.md`、`maintenance/docs/` の SKILL.md 品質チェックリスト（`meta` スキルで引く）
- 登録・配布: `registry/ai-tools.yaml`（ai-tools-knowledge の宣言）、`skills/CATALOG.md` は生成物
- 既存の Copilot 知識との棲み分け: `copilot-writing-plugins/references/components.md`、`github-copilot-observability-docs/SKILL.md`

## 触るファイル

- 新規: `skills/plugins/ai-tools-knowledge/skills/copilot-hooks/SKILL.md`（必要なら `references/`）
- 新規: `skills/plugins/ai-tools-knowledge/skills/copilot-logs/SKILL.md`
- 変更: `copilot-writing-plugins/references/components.md`（hooks の詳細は `copilot-hooks` へリンク）、`github-copilot-observability-docs/SKILL.md`（ログ形式は `copilot-logs` へ）

## 決定事項・注意点

- 実データで分かったことは構造だけを書き、値・本文は書かない（`skills` は公開リポジトリ）。
- `description` は既存の `*-logs`・`codex-hooks` と同じ形（何を説明するか＋使う場面＋対象外の誘導先）にする。
- CATALOG やほかツール向けコピーは生成物。手で直さず lefthook とアンブレラの `just agent-compat-sync` に任せる。

## ルール更新ポイント

- なし（`REFERENCES.md` の「Hooks 専用の作成スキルがあるのは Claude Code と Codex だけ」と `docs/differences/copilot.md` の「フック」節は 03 で直す。同じ `agent-compat` のコミットにまとめるため）。

## 実行中に判明した変更

- 2026-12-04: スキル 2 本（`copilot-hooks` は `references/hooks.md` 付き）とリンクの張り替えを書いた。`skills` でコミット済み（ec0a6c8、アンブレラのポインタは 0881bdc）。調査で分かった 2 点（トークンの主ソース、フックの既定の作業ディレクトリ）を 04・05 に反映した。

## 進め方

- **実行主体**: メインエージェント。コミットは `skills` サブモジュールで `committing` スキル（2 段階コミット）。
- **TODO化**: スキル 1 本 = 1 TODO（`copilot-hooks`・`copilot-logs`）、既存スキルからのリンク張り替えで 1 TODO。
