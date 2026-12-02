---
type: Plan Step
status: planning-breakdown
---

# 導入手順と一覧を整える

## やること

README の導入手順を作り、テンプレート集に登録する。

## 読むべきファイル

`templates/core/AGENTS.md`、Step 05〜07 の成果物、`templates/core/README.md`。必要なら `templates/starter/AGENTS.md`。

## 触るファイル

新規 `templates/core/idea-exploration/README.md`、変更 `templates/core/README.md`。積み上がった成果物の例が必要な場合のみ `templates/starter/`。

## 決定事項

README に対象・前提と限界・コピー対象・リネームと必須置換・ルート指示ファイルからの参照・導入直後の検査を記載する。導入先と保守用のパスを区別し、プレースホルダは `{name}` 形式に揃える。選び方ガイドの場面別一覧と系統表に登録する。

### 完了条件

利用者がコピー先で何を変更し何を実行するか特定でき、`uv run core/check_readmes.py` が通る。スターターを作った場合はその検査も通る。

## ルール更新ポイント

README の前提と限界は当該テンプレートに限り、他との線引きは選び方ガイドに置く。

## 進め方

メインのエージェントがこのステップを1つの TODO として進め、結果を確認する。
