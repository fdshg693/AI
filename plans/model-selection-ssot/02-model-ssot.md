---
type: Plan Step
status: implementing-done
---

# Step 2: モデル選定基準の SSOT と規約ドキュメント

## やること

`registry/models.yaml` を新設し、Step1 の結果を初期値として書く。選定基準と SSOT の書き方を `maintenance/docs/model-selection.md` に書き、既存の SSOT 一覧・アンブレラの `AGENTS.md` から辿れるようにする。

SSOT に持たせる情報（形は実装時に既存 registry の yaml に合わせて決める）:

- `reviewed_at`・`review_interval_days` — 見直しの日付と期限（期限切れは Step3 の検査で警告）
- `roles` — 役割ごとの intelligence 下限と説明。Step1 の結果で simple ≥ 35 / daily ≥ 45 / complex ≥ 58 の 3 つ（long-context は独立させない）
- `models` — 採用モデル。`surfaces` の各 ID には確認日（`verified_at`）を持たせる（OpenRouter で追えない ID の陳腐化を Step3 の期限切れ警告で拾うため）。エイリアス名・役割・OpenRouter ID・評価時の単価（入力/出力 per M）と intelligence・Pareto に載るか・`surfaces`（コア／ツールごとの指定 ID。claude はエイリアスとフル ID の両方）・課金形態の `note`
- `retired` — 退役 ID（またはパターン）と後継。検査でエラーにする
- `allow` — 検査から外すパスのグロブと ID の組（テスト・日付付き検証記録など）。理由必須

初期値は Step1 本文の採用表と [progress/01-research-results.md](progress/01-research-results.md) の数値（2026-12-17 取得）。「未確認」のコア（codex・cursor の実行・cline の kimi / deepseek・agy の neon・copilot の実 API）は `surfaces` に `verified_at` を付けず（または `unverified` と明示し）、Step3 の検査で推奨扱いにしない。Gemini 系はユーザー指定で simple `gemini-3.8-flash`（下限未満の例外）・daily `gemini-4-hydrogen`・complex `gemini-4-neon`。Codex の complex もユーザー指定で `gpt-6.2-sol`（下限未満の例外）を基本にし、`gpt-6.3-astra` は「まれに使う高額枠」として別に持つ。Cursor は自社モデル（composer・grok）の別料金枠を基本にするので役割の下限を当てはめず、`surfaces` 側に理由を書く。Cursor の Gemini 系は不具合報告のため載せない。例外は SSOT に理由付きで書く（下限の検査で誤検知しないように）。退役の初期値は `gpt-5.6-luna`・`claude-sonnet-5`・`claude-haiku-4.5`（`claude-haiku-4-5` 系も）・`google/gemini-2.5-flash`。`gpt-5.6-luna` は参照が 44 件と多いので、Step3 では最初は警告に留めるかを決める。

## 読むべきファイル

- 優先（SSOT の型・置き方の慣習）: `maintenance/docs/repo-ssot-pattern.md`、`registry/local-configs.yaml`（生成ではなく検査の入力という前例。`reason` の書き方）、`maintenance/docs/repo-layout.md` の「置き場所の判定基準」
- 規約ドキュメントの書式: `maintenance/docs/index.md`、既存の OKF Design Decision（`maintenance/docs/static-analysis.md` など最近のもの）
- 実行推奨 Grep: `rg -n "registry/" maintenance/scripts -g '*.py' | head`（registry を読む既存コードの読み込み方）

## 触るファイル

- 新規 `registry/models.yaml` — SSOT 本体
- 新規 `maintenance/docs/model-selection.md` — 選定基準・役割の意味・コスパ算出（openrouter core を使う）・エイリアスとフル ID の使い分け・検査（Step3）・定期更新（Step7）
- 変更 `maintenance/docs/repo-ssot-pattern.md` — 「現在のSSOT」表に 1 行
- 変更 `maintenance/docs/index.md` — 新ドキュメントへのリンク
- 変更 `AGENTS.md`（アンブレラ）— 「モデル選定の SSOT」節
- 変更 `workflow/.links.yaml` — `_umbrella/registry` → `registry` を足す（`tools/.links.yaml` には既にある）。`just links-sync` で作る

## 決定事項・注意点／落とし穴

- ルート直下の旧 skill-tools 向け生成コピーは作らない（`models.yaml` は skill-tools が読まない）。
- サブモジュール単体で開いたときも参照できるよう、registry はアンブレラに置き、サブモジュール側からは Junction 経由（既存の `_umbrella` 等の慣習）で読む。サブモジュールのコードから SSOT を実行時に読ませることはしない（検査はアンブレラで走る）。
- 評価時の単価・intelligence を SSOT に写すのは「なぜ選んだか」を diff で残すため。値は定期更新で上書きするもので、正確な現在値は openrouter-site を見る、と doc に明記する。
- `registry/*.yaml` は precommit fix の glob（`maintenance/scripts/precommit/__main__.py`）に含まれるので、`models.yaml` の変更で生成器が走る。新ファイルで生成結果が変わらないこと（またはその glob から外すこと）を確認する。
- `maintenance/docs/` は OKF。frontmatter（`type: Design Decision` 等）と `description` を既存に合わせる。

## ルール更新ポイント

- `AGENTS.md`（アンブレラ）: モデル ID を書く・変える前に `registry/models.yaml` を見る。変えたら `just models-check`（Step3 で追加）
- `maintenance/docs/repo-ssot-pattern.md`: 表への追加

## 進め方

- **実行主体**: メイン単独（Step1 の判断をそのまま形にするため）。
- **TODO化**: 「yaml」「docs と AGENTS.md」の 2 項目、まとめて 1 コミット。

## 実行中に判明した変更

- Step1 の結果を「やること」に反映した（役割を 3 つに、初期値と退役の初期値）
- 実装（2026-12-17）: `surfaces` は `{core, id, verified_at?, how}`。未確認は `verified_at` を省き、`how` に理由を書く形にした。下限の例外と Cursor の自社モデルは `models[].exception` に書く。`core` には agentflow のコア名に加え `anthropic-api`・`openrouter` を使う。kimi-k3.1-pro の出力単価（$8.1/M）は調査記録に無かったので OpenRouter の API から補った
- `generate_registry_compat.py` は 4 ファイルだけを写すので、`models.yaml` を足しても生成結果は変わらない（precommit の glob から外す必要なし）
