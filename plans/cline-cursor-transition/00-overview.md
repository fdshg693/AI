---
type: Plan
status: ready
steps: # 上から実行順
  01-cursor-rules-readme: todo
  02-research-grok-cli: todo
  03-decide-and-split: todo
  04-registry-and-docs: todo
  99-wrap-up: todo
---

# Cursor から Grok Build への移行に対応する 実装プラン - 概要（親プラン）

検討の経緯は [rough/01-initial-idea.md](rough/01-initial-idea.md)。そこにあった ClinePass の終了は、期限（2027-01-15）が別なので [clinepass-end.md](../clinepass-end.md) に分けた。互いに待たない。

## 要件

- Cursor 向けの設定・スキル・フック・ログの読み取りが、今の製品（Agents Window と、旧 CLI の `agent`）で正しく動き、正しく説明されている。
- 新しい端末版 `grok` で、このリポジトリを開いても害が無い（余計な指示の読み込み、フックの二重の実行）。
- `grok` を正式に対応するツールとして足すかは、調査の結果で決める。

対象外: X のサブスクリプションへの切り替え、Cloud Agents・Origin・Agent SDK。

## 実装ステップ

1. [01-cursor-rules-readme.md](01-cursor-rules-readme.md) — `grok` が `.cursor/rules/README.md` を毎回読む問題を無くす（すぐできる）
2. [02-research-grok-cli.md](02-research-grok-cli.md) — `grok` を隔離した環境で動かし、契約・フック・記録・出力を調べる
3. [03-decide-and-split.md](03-decide-and-split.md) — 対応の範囲を決め、サブモジュールのプランを書く
4. [04-registry-and-docs.md](04-registry-and-docs.md) — アンブレラの `registry/`・`maintenance/` を合わせる
5. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

### サブモジュールのプランと順序

| 順  | リポジトリ      | プラン                                                         | 着手の条件                                           |
| --- | --------------- | -------------------------------------------------------------- | ---------------------------------------------------- |
| A   | `skills/`       | `plans/cursor-docs-grok-build.md`（作成済み）                  | なし。Step 1・2 と並行できる                         |
| B   | `skills/`       | `grok-*` の知識スキル                                          | Step 3                                               |
| C   | `tools/`        | `skill-tools` のフックの登録（要るなら `agents-rules` なども） | Step 3                                               |
| D   | `agent-compat/` | フックキットと `agent-tooling`、続けてログと `agent-live`      | フックは C、ログは B（記録の形式のスキルが先に要る） |
| E   | `workflow/`     | `agentflow` の `grok` コア                                     | Step 3                                               |

B〜E は Step 3 で要ると決めたものだけを書く。Step 4 は B〜E の後に行う。

## 主要な決定事項

| 決定                                                           | 理由                                                                                                                                                    |
| -------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Cursor の契約は旧プランのままにする（2026-12-28 ユーザー決定） | 旧プランは続き、他社モデルの枠も含む。切り替えは任意で、元に戻せない。`registry/models.yaml` の Cursor のモデルの選び方は変えない                       |
| `cursor` の名前は残し、`grok` は足すなら別のツールにする（仮） | 設定フォルダ・フックの形式・時間切れが違う。`cursor` の名前は SDK・設定フォルダ・環境変数に公式に残っている。Step 3 で確定する                          |
| 調査を先に行い、サブモジュールの実装プランはその後に書く       | 旧プランで `grok` が使えるかも、フックが二重に動くかも、まだ分からない。使えないなら、実装の大半が要らない                                              |
| `agentflow` の `cursor` コアは変えない                         | ラフでは `agent` を呼ぶとしていたが、実際は Python の SDK（`cursor-sdk`）を使う。SDK の名前と `CURSOR_API_KEY` は変わらず、CLI の切り替えに影響されない |

## 変更/新規ファイル一覧

（サブモジュールの分は、それぞれのプランに書く）

### 新規

- `.cursor/README.md`（`.cursor/rules/README.md` から移す）

### 変更

- `registry/ai-tools.yaml`、生成される `README.md`、`README_EN.md`
- Step 4 のファイル（Step 3 で確定する）

## ルール更新ポイント

- `maintenance/docs/hook-distribution.md`（Step 4）: `grok` でのフックの動きと、信頼の操作
- `.cursor/README.md`（Step 1）: `.cursor/rules/` に `.md` も置かないこと

## 進め方

- **実行主体**: メインエージェントが順に進める。Step 2 は、ログインと導入の了承がユーザーに要る。
