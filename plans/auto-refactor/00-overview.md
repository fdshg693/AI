---
type: Plan
status: implementing-in-progress
steps:
  01-research: done
  02-workspace-and-gate: done
  03-mvp-loop: done
  04-dogfood: in-progress
  05-finish: todo
  99-wrap-up: todo
---

# 自動リファクタの仕組み（maintenance/auto-refactor）

## 要件

- 1 回の起動で「候補を選ぶ → 直す → 検査する → 採用か破棄」を大量に繰り返す。途中で人に聞かない。
- 対象は次の 2 種類。小さな書き換えの寄せ集めは成果に数えない。
  - **指標**: [static-analysis](../../maintenance/docs/static-analysis.md) の指摘や複雑度を明確に改善するもの
  - **設計**: static-analysis では見つからない設計上の問題（責務の混在、知識の重複、漏れた抽象、逆向きの依存など）を直すもの
- 採用したものは、別の AI エージェントが短時間見て、テストが通っていれば受け入れられる品質にする。
- 実行後に、コミットと証跡からまとめて確認できる。
- モデルは、ひとまず全役割で Claude Code の Sonnet 5.6（`claude-sonnet-5-6`）を使う。
- スクリプトと手順は `maintenance/auto-refactor/` にまとめる。agentflow は必要な分だけラップか拡張する。

## 全体像

1 回の起動を「キャンペーン」、候補 1 件の処理を「サイクル」と呼ぶ。進行・採否・Git 操作は Python が決定論で行い、エージェントは調査・編集・レビューだけをする。

```mermaid
flowchart TD
    A[作業用クローンを作り、基準値を取る] --> B[候補を補充: 指標 / 設計]
    B --> C[仕様を書く（読み取り専用）]
    C -->|直す価値なし| X[見送りを台帳に記録]
    C --> D{既存テストで守られているか}
    D -->|いいえ| E[変更前のコードにテストを足す]
    D -->|はい| F[リファクタする]
    E --> F
    F --> G{ゲート（機械判定）}
    G -->|不合格: 1 回だけ直す| F
    G -->|合格| H{独立レビュー（別セッション）}
    H -->|不合格: 1 回だけ直す| F
    H -->|合格| I[コミットし、証跡を残す]
    G -->|再度不合格| X2[最後の採用時点へ戻し、台帳に記録]
    H -->|再度不合格| X2
    I --> J{N 件ごとの節目}
    X --> J
    X2 --> J
    J -->|全テスト・全解析| B
    J -->|上限・候補切れ| K[レポートを作って終わる]
```

## 実装ステップ

### 1. 調査

[Step 01](01-research.md) で、Sonnet 5.6 の動作、クローンでの全テスト、テストで守られている範囲、費用と時間を実測する。設計の改善を sonnet に任せられるかは過去に測っていないので、ここで手動で小さく試す。

### 2. クローンとゲート

[Step 02](02-workspace-and-gate.md) で、AI を使わない部分を先に作る。悪い変更をわざと入れ、ゲートが止めることを確かめる。

### 3. MVP

[Step 03](03-mvp-loop.md) で、両方の種類の候補を 1 件ずつ最後まで処理するループを作り、少数のサイクルで動かす。

### 4. ドッグフード

[Step 04](04-dogfood.md) で、件数を増やしながら回す。合格基準を満たすまで、直して回し直す。

### 5. 完成

[Step 05](05-finish.md) で、手順・スキル・規約を実態に合わせる。

## 主要な決定事項

- **agentflow は部品として使い、`todo_runner` には載せない。** `run_loop` は検証に失敗しても進み、破棄して戻す手順も無い。候補ごとに採否を決めるこの仕組みとは制御が違う。`common` の `load_config(workflows=)`・`Config.resolve_component()`・`run_agent()`・`RunRecorder` を呼び、ループは `maintenance/auto-refactor/` に持つ。これなら agentflow の登録表を変えずに済み、`agentflow runs show --log-dir` で記録も読める。
- **agentflow の claude コアは 3 点だけ直す。** 今のコアは書き込み先を制限せず、クローンの外へ書いても差分に出ない。利用上限を示すイベントも捨てている。さらに、上限到達や API エラーの結果のあとに SDK が投げる `ResultError` をそのまま通すので、`limit_exceeded` も費用も返らない（[調査結果](progress/01-research-results.md#e-大量に回すときの制約)）。「書き込みを指定した範囲に限る」「利用上限を見分ける」「エラーの結果を例外ではなく `AgentResult` で返す」を汎用の機能として直す。
- **worktree ではなく、サブモジュール込みの使い捨てクローンで動かす。** 既存の `dogfood.py` の worktree では、editable インストールとコンソールスクリプトがメインのチェックアウトを指し、CLI を呼ぶテストが変更前のコードを試してしまう。アンブレラの worktree にはサブモジュールも入らない。専用の `.venv` を持つクローンなら、変更後のコードを本当に試せて、作業中のツリーにも触れない。
- **採否はエージェントの自己申告で決めない。** ゲートを通り、かつ実装者の説明を見せない別セッションのレビューを通ったものだけを採用する。迷ったら破棄する。採用率より、採用したものの正しさを優先する。
- **テストは変更前のコードで先に通す。** 守りの薄い対象には先にテストだけを足して別コミットにし、リファクタ中はテストを変更禁止にする。足したテストは、対象にわざと不具合を入れて落ちることも確かめる。
- **1 候補 = 1 リポジトリ・1 つの主張。** 採用 1 件につき `refactor` コミット 1 つと、必要なら先行する `test` コミット 1 つ。単独で revert できる大きさに保つ。
- **判定する側のコードは対象外にする。** 自動リファクタ自身、`maintenance/scripts/`、agentflow、ruff などの設定を直させると、基準が動く。
- **push も作業ブランチへのマージも自動ではしない。** 結果は `auto-refactor/<id>` ブランチとして取り込める形で渡す。
- **既存ルールとの関係。** `finding-refactor-targets` は「順位の上位を順に機械的に書き換えない」「対象はユーザーと決める」「大きさの判定を agentflow に渡さない」と定めている。この仕組みでは、候補ごとの仕様・ゲート・独立レビュー・見送りの記録がその代わりになる。Step 05 で例外として明記し、手動の手順はそのまま残す。
- **レビュー役も同じモデルである弱さは、実測で補う。** 欠陥を入れた差分をどれだけ止められるかを Step 04 で測る。基準に届かなければ、レビュー役だけ上位モデルに替える案をユーザーに出す。

## 変更/新規ファイル一覧

| パス                                                                     | 種別 | 内容                                                                                                                                                                 |
| ------------------------------------------------------------------------ | ---- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `maintenance/auto-refactor/`                                             | 新規 | `README.md`・`AGENTS.md`・`CLAUDE.md`・`pyproject.toml`・`config.example.toml`・`scope.toml`・`gate.toml`・`decisions.jsonl`・`auto_refactor/`・`prompts/`・`tests/` |
| `pyproject.toml`・`uv.lock`                                              | 変更 | uv workspace のメンバーに追加                                                                                                                                        |
| `justfile`                                                               | 変更 | `just auto-refactor ...`                                                                                                                                             |
| `registry/models.yaml`                                                   | 変更 | Sonnet 5.6 の登録と確認日                                                                                                                                            |
| `registry/local-configs.yaml`                                            | 変更 | `config.toml` と example の宣言                                                                                                                                      |
| `workflow/agentflow/`                                                    | 変更 | 書き込み範囲の制限（Step 02）、利用上限の判別とエラーの結果の返し方（Step 03）。SDK の更新は不要                                                                     |
| `maintenance/docs/auto-refactor.md`                                      | 新規 | 設計判断・ゲートの基準・限界                                                                                                                                         |
| `maintenance/docs/static-analysis.md`・`maintenance/docs/repo-layout.md` | 変更 | 自動化との関係、置き場所                                                                                                                                             |
| `maintenance/plugin/skills/running-auto-refactor/SKILL.md`               | 新規 | 起動・監査・取り込みの手順                                                                                                                                           |
| `maintenance/plugin/skills/finding-refactor-targets/SKILL.md`            | 変更 | 自動で回す場合の入口と例外                                                                                                                                           |
| `README.md`・`maintenance/README.md`・`maintenance/plugin/README.md`     | 変更 | 一覧に追加                                                                                                                                                           |
| `plans/auto-refactor/progress/`                                          | 新規 | 調査結果・各ラウンドの結果・完了記録                                                                                                                                 |

## ルール更新ポイント

- Step 01: モデル ID は `registry/models.yaml` に先に登録し、`just models-check` を通す。
- Step 02: ローカル設定を足すので `registry/local-configs.yaml` に宣言する。端末側の設定が増えるなら `registry/device-setup.yaml` にも書く。
- Step 05: 設計判断は `maintenance/docs/auto-refactor.md`、操作は `running-auto-refactor` スキルを正本にし、互いに重複させない。
- agentflow の変更は、workflow でコミットしてからアンブレラのポインタを更新する。

## 進め方

メインのエージェントが Step 01 から順に進める。1 ステップを 1 つの TODO とし、Step 04 はラウンドごとに分ける。課金を伴う実行の前に、件数と費用の上限をユーザーに伝える。

## 実行中に判明した変更

- Step 01（2026-12-23）: 前提はほぼ成り立ち、方針は変えない。claude コアの修正を 1 点追加し、テストの流し方・不具合を入れる検査の手段・費用の見積もりを Step 02〜04 に反映した。
- Step 02（2026-12-23）: クローンとゲートができた。TS/JS のコードは守りの強さを測れないので、当面は採用しない。Step 03 が使う入口は Step 03 の「Step 02 で用意したもの」に書いた。
- Step 03（2026-12-23）: 6 サイクルが無人で最後まで進み、採用 4・破棄 2、$6.84。時間のほとんどはゲートで、1 件 14〜19 分かかる。破棄と手直しの原因は Step 04 に書いた。
- Step 04（2026-12-24、途中）: 段階 1 に 2 回目で合格した。1 回目は構造の欠陥を 3 件通したので、レビューの材料と指示を直した（[記録](progress/04-round-1-trial.md)）。 段階 2 は採用 9 件・$9.94 で、監査は「そのまま受け入れる」8・「手直しが要る」1。仕組みの不具合を 2 件直した（[記録](progress/04-round-2.md)）。 段階 3 は採用 23 件・$21.47 で、監査は全件「そのまま受け入れる」。取り込み済み（[記録](progress/04-round-3.md)）。 同じ版で流した `round4` は採用 19 件・$30.28 で、監査は「そのまま受け入れる」18・「手直しが要る」1。合計 42 件で、合格基準を満たした。取り込み済み（[記録](progress/04-round-4.md)）。 そのあと、無駄の大きかった 3 つの問題を直した。直した版での試し直しの範囲は未定（[メモ](progress/04-implementation-notes.md)）。
