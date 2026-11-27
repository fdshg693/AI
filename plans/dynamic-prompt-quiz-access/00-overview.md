---
type: Plan
status: implementing-in-progress
order: 2/2
depends_on:
  - ../dynamic-prompt-admin-firestore/00-overview.md # Step 02（Firestore）と Step 06（管理 Web のローカル）が完了していること。Step 07 は着手条件にしない
---

## 実装ステータス

- [x] [01-slug-urls.md](01-slug-urls.md) — スラッグ付き URL でクイズを個別に開く
- [x] [02-quiz-gate.md](02-quiz-gate.md) — 一時キー、固定パスワード、回数制限、期限
- [ ] [03-admin-password.md](03-admin-password.md) — 管理 Web でパスワードとリンクを操作する

# dynamic_prompt の複数クイズと入口の認証 - 概要

対象は [dynamic_prompt](../../mcps/dynamic_prompt/AGENTS.md)。クイズをスラッグ付きの URL で何件でも開けるようにし、公開 HTTP では固定パスワードと短命の一時キーで入口を守る。パスワードの設定と失効は管理 Web に置く。

## 要件

- 各クイズに推測不能なスラッグを付け、`send_quiz` と `send_free_quiz` はスラッグを含むフル URL を返す。開いたページはその 1 件だけを DB から読む。
- 公開 HTTP でパスワードが設定済みのあいだは、固定パスワードと短命の一時キーが両方そろわないと問題文も回答送信も単語保存もできない。パスワードは MCP のツール戻り値に含めない。
- 固定パスワードの設定、更新、失効は管理 Web から行う。失効は世代を上げ、発行済みクッキーを期限前に切る。漏れたリンクだけ止める操作は、パスワードの失効とは別に持つ。
- パスワード未設定の公開 HTTP と、ローカル stdio は、今の無認証のクイズ画面を残す。

## 実装ステップ

1. [01-slug-urls.md](01-slug-urls.md) — スラッグと `/q/{slug}`。認証はまだ掛けない
2. [02-quiz-gate.md](02-quiz-gate.md) — 一時キー、パスワード照合、クッキー、回数制限、期限。管理 API まで
3. [03-admin-password.md](03-admin-password.md) — 管理 Web の設定・失効・リンク再発行

02 は 01 の後。03 は 02 の後。本番でゲートをオンにするのは 03 が載り、管理画面からパスワードを入れられるようにしてから。

## 主要な決定事項

| 決定                                                                                                              | 理由                                                                                                                                                |
| ----------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| 公開 URL の鍵はセッション ID ではなく推測不能なスラッグにする                                                     | 連番は列挙できる。セッション ID は内部とツール戻り値の識別子として残す                                                                              |
| 中身はスラッグで DB から読む。メモリ上の単一キューは stdio のルート画面用に残す                                   | Cloud Run はインスタンス間でキューを共有しない。複数タブは URL が本体                                                                               |
| ブラウザへ出す問題文から `correct_index` と `model_answer` を外す                                                 | 未回答の取得が正答を含んでいる。採点はサーバーが持つ値で行う                                                                                        |
| ゲートが掛かるのは `TRANSPORT=http` かつ `DATA_BACKEND=firestore` かつパスワード設定済みのとき                    | 本番は Firestore。stdio とパスワード未設定の公開は今の挙動を維持する                                                                                |
| パスワード未設定（世代 0、ハッシュなし）はゲートなし。失効（世代が 1 以上、ハッシュなし）はクイズデータを返さない | コードを出しただけで公開クイズが閉じない。閉じる操作は管理画面の失効に寄せる                                                                        |
| 長期の秘密は管理画面から管理 API へ渡し、Python 側だけがハッシュを保存する                                        | モデルのツール結果にも、管理画面の再表示にも、YAML にも置かない。ハッシュ実装を二箇所に分けない                                                     |
| 一時キーはサーバーが発行する乱数。URL に載せ、保存するのはハッシュだけ                                            | 会話に載る秘密と、利用者が覚える秘密を分ける。クライアントがパスワードから導出しない                                                                |
| 期限、ロック回数、クッキー署名鍵はプロンプト YAML に置かない                                                      | `reload_config` や YAML 編集の経路に、入口の境界を混ぜない                                                                                          |
| ゲート中に問題を返すのはスラッグ付きの API だけ。クッキーがあっても `/api/pending` や整数 ID への送信は開けない   | 一度パスワードを通すと最新 1 件と連番 ID が開く、という抜けを残さない。漏れたリンクの失効は、そのスラッグの一時キーを止めた結果としてデータも止まる |
| 01 単独では本番に出さない。ゲートを本番で有効にするのは 03 の後                                                   | スラッグ URL だけが先に出ると、その URL が無認証のまま会話に載る。パスワードを入れる画面が無い状態でゲートだけを閉じると、利用者が復帰できない      |

## 変更/新規ファイル一覧

（各ファイルの役割は各ステップ）

### 新規

- `mcps/dynamic_prompt/src/dynamic_prompt/quiz_gate.py` — 照合、クッキー、期限、回数制限
- `mcps/dynamic_prompt/src/dynamic_prompt/tests/test_quiz_gate.py`
- `mcps/dynamic_prompt/admin-web/src/app/(app)/quizzes/` — パスワードとリンクの画面

### 変更

- `mcps/dynamic_prompt/src/dynamic_prompt/repo/` — スラッグ、資格情報、一時キー、失敗回数（SQLite と Firestore）
- `mcps/dynamic_prompt/src/dynamic_prompt/quiz_server.py`、`main.py`、`tools.py`、`admin_api.py`
- `mcps/dynamic_prompt/src/dynamic_prompt/static/` — スラッグの読み込みとパスワード入力
- `mcps/dynamic_prompt/admin-web/src/app/(app)/layout.tsx`
- `mcps/dynamic_prompt/src/dynamic_prompt/repo/__init__.py` — Firestore の `RepoBundle` 組み立て
- `mcps/dynamic_prompt/docs/SCHEMA.md`、`docs/ARCHITECTURE.md`、`docs/INFRA.md`、`README.md`、`TOOLS.md`
- `mcps/dynamic_prompt/.env.example`、`infra/terraform/variables.tf`、`cloud_run.tf`、`terraform.tfvars.example`

## ルール更新ポイント

- `mcps/dynamic_prompt/docs/ARCHITECTURE.md`（01・02）: スラッグのルートと、ゲートが掛かる条件、クッキーの境界。
- `mcps/dynamic_prompt/docs/SCHEMA.md`（01・02）: スラッグ、資格情報、一時キー、失敗回数。管理画面はこの形を読む。
- `mcps/dynamic_prompt/TOOLS.md` と `README.md`（01・02）: ツールが返す URL と、再発行ツール。
- `mcps/dynamic_prompt/docs/INFRA.md`（02）: `QUIZ_COOKIE_SECRET`。見本だけをコミットし、実体は既存の `terraform.tfvars` と `.env` の gitignore に乗せる。
- `mcps/dynamic_prompt/AGENTS.md` と `admin-web/AGENTS.md`、`src/dynamic_prompt/AGENTS.md`、`repo/AGENTS.md`（02・03）: クイズ入口、ゲートの束、管理画面の地図を 1 行ずつ更新する。
- アンブレラ `mcps/AGENTS.md`: このプランへのリンク。プラン作成時に足す。

## 進め方

- **TODO化**: ステップ 1 件を 1 TODO にする。各ステップの「進め方」に書いた単位が 1 コミット（`dynamic_prompt` はサブモジュールなので、中でコミットしてからアンブレラのポインタを更新する）。
- **着手順**: 01 → 02 → 03。本番リリースは 03 まで含めてから、管理画面でパスワードを設定する。
- **着手条件**: [dynamic-prompt-admin-firestore](../dynamic-prompt-admin-firestore/00-overview.md) の Step 02 と Step 06 が完了していること。Step 07（管理 Web の本番デプロイ）が未完了でも実装は始める。本番でこのゲートを使う前に、管理 Web が本番へ出ていること。
