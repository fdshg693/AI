---
type: Plan Step
status: planning-breakdown
---

# 導入手順と一覧を整える

## やること

README の導入手順を作り、テンプレート集に登録する。

## 読むべきファイル

**導入するもの（高）**: `templates/core/idea-exploration/AGENTS.md`、`guides/`、`references/`、lint とテストを確認し、コピー先と検査コマンドを確かめる。

**登録・保守（高）**: `templates/core/AGENTS.md` と `templates/core/README.md` で一覧の更新箇所と前提・限界の役割を確認する。

**任意の積み上げ例（必要時）**: `templates/starter/AGENTS.md` でスターターの作成と検査を確認する。

## 触るファイル

新規 `templates/core/idea-exploration/README.md`、変更 `templates/core/README.md`。積み上がった成果物の例が必要な場合のみ `templates/starter/`。

## 決定事項

README に対象・前提と限界・コピー対象・リネームと必須置換・ルート指示ファイルからの参照・導入直後の検査を記載する。導入先と保守用のパスを区別し、プレースホルダは `{name}` 形式に揃える。選び方ガイドの場面別一覧と系統表に登録する。

### 完了条件

利用者がコピー先で何を変更し何を実行するか特定でき、`uv run core/check_readmes.py` が通る。スターターを作った場合はその検査も通る。

### 導入手順に記す内容

1. 導入先で必要な入口、ガイド、雛形、lint を列挙し、それぞれのコピー元とコピー先を明記する。README 自体や記入例をコピーするかどうかも明示する。
2. リネーム・必須の `{name}` 等の置換、導入先ルートの `AGENTS.md` 等からの参照の追加を示す。導入先に既存の指示がある場合は追記する。
3. 初回検査と最初の探索への入口を示す。利用時のコマンドは導入先、保守時のコマンドは `core/idea-exploration/` を基準にする。
4. `core/README.md` の「場面から選ぶ」と該当系統表に登録し、`knowledge-vault` の長期蓄積、`plans` / `repo-plans` の実行計画との線引きを必要箇所に集約する。

Step 05〜07 で確定した実際のファイル名を使い、存在しないコマンドやフォルダをコピー対象に書かない。スターターは成果物が積み上がった別の利用例が必要な場合に限り、`starter/AGENTS.md` に従う。

## ルール更新ポイント

README の前提と限界は当該テンプレートに限り、他との線引きは選び方ガイドに置く。

## 進め方

メインのエージェントがこのステップを1つの TODO として進め、結果を確認する。
