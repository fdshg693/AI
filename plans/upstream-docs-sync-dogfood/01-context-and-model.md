---
type: Plan Step
status: implementing-done
---

# Step1: 出力の圧縮とサブエージェントのモデル指定

## やること

- `refresh_and_diff.py` の実行出力を、起動元が判断に要る分だけに絞る。
  - 生成スクリプトの出力は成功時は出さず（または末尾数行だけ）、失敗時だけ末尾 N 行を出す。
  - 差分ファイルの列挙は、件数が多いとき（目安 10 件超）は件数・合計サイズ・上位数件だけ出し、全件は `Diff folder` に書く索引ファイル（例: `_index.tsv`。`.diff` 以外の拡張子にして、要約役が差分と取り違えない名前にする。パスと行数・バイト数）へ回す。
- 手順 4 の起動単位を「差分ファイルごと」から「束ごと」に変える。小さい差分は 1 つのサブエージェントにまとめ、大きい差分（目安: 数百 KB 超）は分割して読ませる。分割しても片数が多すぎる差分（目安: 数 MB 超。`claude-code` の llms-full.txt が全面的に変わったときなど）は要約に回さず、起動元がユーザーに「`llms.txt` 側の差分（ページ一覧）だけで進めるか」を確認する上限を設ける。束ね・分割はスクリプト側で決めて索引に書くか、SKILL.md の規則にするかを実装時に決める（スクリプト側に寄せるほうが起動元の判断が減る）。入力単位が「差分ファイル」から「束・分割片」に変わるので、SKILL.md の手順 4（渡すパス）・手順 5（「差分ファイルの該当部分だけを読む」）・制約と、README の差分の書き出しの説明（「出力ごとに個別ファイル」）を合わせて直す。
- SKILL.md の手順 4〜6 に Agent ツールの `model` を明記する。
  - 手順 4（差分の要約）: `haiku`
  - 手順 5（影響スキルの特定）: 既定は `haiku`。2 段階目の判断が粗い場合に備えて「根拠が薄い候補だけ `sonnet` で読み直す」逃げ道を書く
  - 手順 6（スキルの編集）: `sonnet`（推測で仕様を足さない・既存記述を保つ判断が要るため）。小さな置換で済むものは `haiku` 可
  - 最終的な割り当ては Step2 の結果で見直す。
- README.md に使い分けとその理由、`aim`/`aim2` を使わない理由を書き、SKILL.md の `meta.version` を上げる。

## 読むべきファイル

- 出力の現状把握（優先）
  - `maintenance/plugin/skills/upstream-docs-sync/scripts/refresh_and_diff.py` の `run_target` と `run_generator`（出力の組み立て・生成スクリプト出力の扱い）
  - `maintenance/plugin/skills/upstream-docs-sync/SKILL.md` 手順 2・4〜6、制約
- 大きさの見積もり
  - `skills/plugins/ai-tools-knowledge/skills/copilot-cli-docs/output/` の topics/commands の件数
  - `skills/plugins/cc-knowledge/skills/claude-code-docs/output/llms-full.txt` のサイズ
- モデル指定の書き方
  - `plans/guides/claude-code-execution.md`（`model: haiku` の使い方）

## 触るファイル

- `maintenance/plugin/skills/upstream-docs-sync/scripts/refresh_and_diff.py`（変更）: 出力の圧縮、索引ファイル、必要なら束ね・分割
- `maintenance/plugin/skills/upstream-docs-sync/SKILL.md`（変更）: 手順 4〜6 のモデル指定と起動単位、`meta.version`
- `maintenance/plugin/skills/upstream-docs-sync/README.md`（変更）: モデルの使い分け・出力の方針

## 決定事項

- `--list` は変えない（16 行で十分小さい）。
- `allowed-tools` と `meta.requires_install`/`requires_env` は変えない（`aim`/`aim2` は使わない）。
- 差分の索引はファイルに書き、標準出力には要点だけを出す（起動元は件数と場所が分かればよく、中身はサブエージェントが読む）。
- 生成スクリプトの出力を消すと失敗の切り分け（手順 3）ができなくなるので、失敗時は残す。
- 注意: `--no-fetch` の挙動と `state/` の更新条件は変えない。既存の `temp/upstream-docs-sync/diff/<ID>/*.diff` の消し方に索引ファイル・分割片も含める（古い索引を今回分と取り違えないため）。
- 注意: `claude-code` の llms-full.txt の差分を分割するとき、行の途中では切らない。hunk の境目を優先し、上限を超える hunk だけ行の境目で切って `@@` ヘッダを付け直す（下の「実行中に判明した変更」）。

## ルール更新ポイント

- `upstream-docs-sync/README.md` の「保守時の原則」: 起動元の出力は要点だけ・詳細は索引ファイル、サブエージェントのモデルの使い分け。

## 進め方

- **実行主体**: メイン。スクリプト変更後、`--no-fetch` で既存の state と出力を比べて出力の形を確認する（取得しないので state を壊さない）。
- **TODO化**: スクリプトの出力圧縮・SKILL.md のモデル指定と起動単位・README の 3 項目。

## 実行中に判明した変更

- 束ね・分割はスクリプト側に寄せた（`_bundle-NN.txt` を束ごとに書き、起動元はそのパスを渡すだけ）。上限は 1 片・1 束 200KB、`Oversize` は 3MB。
- 「hunk の途中で切らない」は守れなかった。llms-full.txt の 1 日違いの版で単一 hunk が最大 4.3MB あり、hunk 境目だけでは片が要約役に入らない。上限を超える hunk は行の境目で切り、`@@` ヘッダを付け直す。根拠と検証は [progress/01-implementation-notes.md](progress/01-implementation-notes.md)。
