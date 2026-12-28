---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  01-cursor-rules-readme: done
  02-research-grok-cli: in-progress
  03-decide-and-split: done
  04-registry-and-docs: done
  99-wrap-up: todo
---

# Cursor から Grok Build への移行に対応する 実装プラン - 概要（親プラン）

検討の経緯は [rough/01-initial-idea.md](rough/01-initial-idea.md)。そこにあった ClinePass の終了は、期限（2027-01-15）が別なので [clinepass-end.md](../clinepass-end.md) に分けた。互いに待たない。

## 要件

- Cursor 向けの設定・スキル・フック・ログの読み取りが、今の製品（Agents Window と、旧 CLI の `agent`）で正しく動き、正しく説明されている。
- 新しい端末版 `grok` で、このリポジトリを開いても害が無い（余計な指示の読み込み、フックの二重の実行）。
- `grok` は、対応するツールとしては足さない（Step 3 で決定）。

対象外: `grok` 用のスキル・フック・ログ・`agentflow` のコア、X のサブスクリプションへの切り替え、Cloud Agents・Origin・Agent SDK。

## 実装ステップ

1. [01-cursor-rules-readme.md](01-cursor-rules-readme.md) — `grok` が `.cursor/rules/README.md` を毎回読む問題を無くす（すぐできる）
2. [02-research-grok-cli.md](02-research-grok-cli.md) — `grok` を隔離した環境で動かし、契約・フック・記録・出力を調べる
3. [03-decide-and-split.md](03-decide-and-split.md) — 対応の範囲を決め、サブモジュールのプランを書く
4. [04-registry-and-docs.md](04-registry-and-docs.md) — アンブレラの `registry/`・`maintenance/` を合わせる
5. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

### サブモジュールのプランと順序

Step 3 で「対策だけ」と決めたので、書くのは次の 2 つだけ。互いに待たず、どちらから始めてもよい。Step 4 は両方が終わった後に行う。

| リポジトリ      | プラン                                                    | 内容                                                   |
| --------------- | --------------------------------------------------------- | ------------------------------------------------------ |
| `skills/`       | `plans/cursor-docs-grok-build.md`（完了。削除の了承待ち） | `cursor-*` スキルを今の公式文書に合わせる              |
| `agent-compat/` | `plans/grok-hook-guard.md`（完了・削除済み）              | Claude Code 用のフックを `grok` で動かさない判定を足す |

`grok-*` の知識スキル、`skill-tools` のフックの登録、`grok` 用のフックとログ、`agentflow` の `grok` コアは作らない。

## 主要な決定事項

| 決定                                                                         | 理由                                                                                                                                                             |
| ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Cursor の契約は旧プランのままにする（2026-12-28 ユーザー決定）               | 旧プランは続き、他社モデルの枠も含む。切り替えは任意で、元に戻せない。`registry/models.yaml` の Cursor のモデルの選び方は変えない                                |
| `grok` への対応は足さず、害を無くす対策だけを行う（2026-12-28 ユーザー決定） | `grok` を使う予定が無い。使うことにしたら、別のプランで足す                                                                                                      |
| `cursor` の名前は残す                                                        | 設定フォルダ・フックの形式・時間切れが `grok` と違う。`cursor` の名前は SDK・設定フォルダ・環境変数に公式に残っている                                            |
| 旧 CLI の自動の切り替えは、この端末では止めたままにする                      | `~/.cursor/grok-switch-opt-out.json` を置いてある（Step 2）。切り替わると `agent` が `grok` になり、`cursor-*` スキルと `interactive-cli-wrapper` の前提が崩れる |
| 調査を先に行い、サブモジュールの実装プランはその後に書く                     | プランを書いた時点では、旧プランで `grok` が使えるかも、フックが二重に動くかも分からなかった                                                                     |
| `agentflow` の `cursor` コアは変えない                                       | ラフでは `agent` を呼ぶとしていたが、実際は Python の SDK（`cursor-sdk`）を使う。SDK の名前と `CURSOR_API_KEY` は変わらず、CLI の切り替えに影響されない          |

## ユーザーへの確認事項と回答

- 2026-12-28 `grok` にどこまで対応するか → **対策だけ**。旧プランで `grok` を使えるかは未確認のまま決めた。
  - Step 3 の判断表では、使えるなら知識スキル（B）も、旧 CLI が自動で切り替わるなら B〜D も足すことになっている。ユーザーの決定を表より優先する。
  - 旧 CLI に自動の切り替えの仕組みがあること（Step 2。サーバー側の許可は未確認）は、この質問では示していない。この Mac では止めてあるので、決定はそのままにし、`99-wrap-up.md` の報告事項に残す。

## 変更/新規ファイル一覧

（サブモジュールの分は、それぞれのプランに書く）

### 新規

- `.cursor/README.md`（`.cursor/rules/README.md` から移す）

### 変更

- `registry/ai-tools.yaml`、生成される `README.md`、`README_EN.md`
- Step 4 のファイル（[04-registry-and-docs.md](04-registry-and-docs.md)）

## ルール更新ポイント

- `maintenance/docs/hook-distribution.md`（Step 4）: `grok` ではこのリポジトリのフックを動かさないこと（実機で未確認なら、そう書く）
- `.cursor/README.md`（Step 1）: `.cursor/rules/` に `.md` も置かないこと

## 進め方

- **実行主体**: メインエージェントが順に進める。
- **Step 2 の残り**: 「対策だけ」に決めたので、ログインが要る観点（1・3・4・6・7 の実機の部分）は、この先の作業に要らない。ログインせずに打ち切ってよい。打ち切るときは、未確認の観点を Step 2 の調査結果に書いて `done` にする。
