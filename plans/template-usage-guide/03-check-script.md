---
type: Plan Step
status: planning-breakdown
---

# Step3: 検査スクリプト core/check_readmes.py

## やること

- `templates/core/check_readmes.py` を作る（標準ライブラリのみ）。テンプレート集のルートで `uv run core/check_readmes.py` として実行する。検査内容：
  1. `core/` 直下でテンプレートとみなすフォルダ（`README.md` と `AGENTS.md` を持つもの）が、すべて core/README.md の `## 一覧` 節の中にリンクで載っている
  2. 各テンプレートの README に `## 前提と限界` 節がある
  3. その節の中に、他のテンプレートのフォルダ名が出てこない
  4. 各テンプレートの README に「別テンプレート」という言い回しがない
- 問題は `path:line: メッセージ` の形式で出力し、1 件でもあれば終了コード 1 にする。

## 読むべきファイル

### 出力形式・書き方を合わせるため（必読）

- `templates/starter/check_starters.py`（docstring・`path:line:` 形式・終了コード）
- `templates/core/plans/lint_plans.py`（見出しの抜き出し方）

## 触るファイル

- 新規：`templates/core/check_readmes.py`

## 決定事項

- 3 の照合は単語境界つきで行う（`plans` が `repo-plans` の一部で誤検知しないよう、前後がハイフン・英数字でないことを条件にする）。
- 検査対象のフォルダは自動で拾う。テンプレート名の一覧を定数で持たない（追加のたびにスクリプトを直さずに済むように）。
- lefthook には載せない（理由は概要の決定事項）。

## ルール更新ポイント

- 実行コマンドを core/AGENTS.md に書く（Step4）

## 進め方

メインのエージェントが書き、Step1・2 の結果がエラー 0 になること、わざと節を消した README で失敗することを確かめる。1 TODO・1 コミット。
