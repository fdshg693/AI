---
type: Plan Step
status: implementing-done
---

# Step 2: 一時キーと固定パスワード

> [01-slug-urls.md](01-slug-urls.md) の後。管理画面は [03-admin-password.md](03-admin-password.md)。このステップで照合と管理 API までを終え、画面は 03。

## やること

公開 HTTP でパスワードが設定済みのあいだ、クイズの問題文・送信・単語保存を、固定パスワードと短命の一時キーの両方で守る。失敗回数と期限をデータバックエンドに置く。stdio と、パスワード未設定の公開 HTTP は変えない。

## 読むべきファイル

**管理 API の認証の型（優先度: 高）**

- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/admin_api.py` — Bearer は `hmac.compare_digest`。トークン未設定ならルート自体が無い
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/tests/test_admin_api.py` — 実サーバを起動しない ASGI テスト
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/main.py` — 管理ルートは `Mount("/")` より前

**ゲートを掛けるルートと、掛けない起動（優先度: 高）**

- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/quiz_server.py` の `quiz_routes()`。stdio と HTTP は同じリストを展開する。ゲート用ハンドラもここへ足す
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/tools.py` の両送信ツール — Step 1 の URL に一時キーを足す位置
- Grep: `DATA_BACKEND` と `TRANSPORT` — `main.py` と `repo/__init__.py`。ゲートの条件はここにある値だけを見る

**秘密を置いてはいけない場所（優先度: 中）**

- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/prompts/app_config.yaml` — 期限やロック回数をここに足さないための確認
- 読む: `mcps/dynamic_prompt/infra/terraform/variables.tf` の `mcp_admin_token` — デフォルトなしの秘密変数の書き方
- 読む: `mcps/dynamic_prompt/.env.example` と `infra/terraform/terraform.tfvars.example`

## 触るファイル

### 新規

- `mcps/dynamic_prompt/src/dynamic_prompt/quiz_gate.py` — パスワード照合、一時キー、クッキー、期限、失敗回数
- `mcps/dynamic_prompt/src/dynamic_prompt/tests/test_quiz_gate.py` — 下記の決定事項を SQLite で通す

### 変更

- `mcps/dynamic_prompt/src/dynamic_prompt/repo/base.py` — 資格情報、一時キー、失敗回数の Protocol を `RepoBundle` に足す
- `mcps/dynamic_prompt/src/dynamic_prompt/repo/__init__.py` — `build_firestore_repo` が返す `RepoBundle` にゲート用の束を足す
- `mcps/dynamic_prompt/src/dynamic_prompt/repo/sqlite_repo/__init__.py` — `build_sqlite_repo` も同じ束にする
- `mcps/dynamic_prompt/src/dynamic_prompt/repo/sqlite_repo/` と `repo/firestore_repo.py` — 同じ形の保存。Firestore は複合インデックスを足さない。失敗回数の加算はトランザクション
- `mcps/dynamic_prompt/src/dynamic_prompt/admin_api.py` — パスワードの設定と失効、リンクの発行と失効、状態の取得。既存の Bearer
- `mcps/dynamic_prompt/src/dynamic_prompt/tools.py` — ゲート対象のときだけ URL に生の一時キーを載せる。同じセッションへの再発行ツール
- `mcps/dynamic_prompt/src/dynamic_prompt/quiz_server.py`、`main.py` — ゲート中のデータの出入口はスラッグ付き API だけ
- `mcps/dynamic_prompt/src/dynamic_prompt/static/quiz.html`、`quiz.js`、`quiz.css` — 有効な一時キーがあるときだけパスワード欄を出す
- `mcps/dynamic_prompt/docs/SCHEMA.md`、`docs/ARCHITECTURE.md`、`docs/INFRA.md`、`TOOLS.md`、`README.md`
- `mcps/dynamic_prompt/.env.example`、`infra/terraform/variables.tf`、`cloud_run.tf`、`terraform.tfvars.example` — `QUIZ_COOKIE_SECRET`
- `mcps/dynamic_prompt/src/dynamic_prompt/tests/test_repo_contract.py`、`test_admin_api.py`

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                      | 理由                                                                                                                                                                                                   |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| ゲート条件は `TRANSPORT=http` かつ `DATA_BACKEND=firestore` かつパスワードのハッシュがあること                                                                                                                            | stdio はループバック。未設定の本番は今の無認証を維持する                                                                                                                                               |
| 失効もパスワードの更新も、ハッシュの書き換えと同時に世代を進める。失効はハッシュを消したうえで世代が 1 以上。この状態ではクイズデータを返さない                                                                           | 未設定（世代 0、ハッシュなし）と区別する。更新で世代を上げないと、古いパスワードで発行したクッキーが期限まで残る                                                                                       |
| パスワードの設定・更新・失効、一時キーの発行・失効は Bearer の管理 API だけが書く                                                                                                                                         | ハッシュは Python の scrypt に一本化する。管理画面は 03 でこの API を呼ぶ。平文は保存せず、レスポンスにも返さない                                                                                      |
| 一時キーを URL に載せるのは、ゲート条件を満たすときだけ（公開 HTTP、Firestore、パスワード設定済み）。stdio と未設定の公開には付けない                                                                                     | 検証されないキーを URL に載せない                                                                                                                                                                      |
| 一時キーはサーバー発行の乱数。保存はハッシュのみ。入口のクエリに生値を載せ、照合成功のリダイレクトでクエリを外す                                                                                                          | 会話とアクセスログに残る時間を、入口の一度きりに短くする。パスワードからクライアント側で作らない                                                                                                       |
| パスワード欄を出すのは、スラッグが存在し、クエリの一時キーがそのスラッグの期限内・未失効のキーと一致するときだけ。それ以外は 404                                                                                          | キーが無い URL でパスワードを試せない。不一致は失敗回数を増やさない、という行とセット                                                                                                                  |
| 一時キーは期限まで複数回使える。単回消費にしない                                                                                                                                                                          | クッキーを貰う前の再読込で、正当な利用者が入れなくなる                                                                                                                                                 |
| 照合に成功したら httpOnly クッキーを出す。中身は世代と期限。`Path=/`、`SameSite=Lax`、HTTPS のときだけ `Secure`。署名は `QUIZ_COOKIE_SECRET`                                                                              | パスワードをクエリに載せない。stdio の http で `Secure` を付けるとクッキーが残らない                                                                                                                   |
| パスワード設定済みで署名鍵が無いときは、クイズデータを返さず起動ログに理由を出す                                                                                                                                          | 署名できないクッキーでゲートを開けない                                                                                                                                                                 |
| 失敗回数は資格情報 1 件に対して、トランザクションでデータバックエンドへ書く。プロセスメモリに置かない                                                                                                                     | 台数や同一プロセス内の並行で加算を取りこぼさない。スラッグごとに数えない（漏れた URL が複数あるとカウンタが割れる）。連続失敗は正規の利用者もロックする。ロックは期限付き                              |
| スラッグ不一致と一時キー不一致は 404 で、失敗回数を増やさない。パスワード不一致だけが増やす                                                                                                                               | 存在確認と総当たりを分け、利用者自身のロックを避ける。ロックは期限付きで、永続にしない                                                                                                                 |
| ゲート中にデータを返すのは `GET /api/quizzes/{slug}`、`POST /api/quizzes/{slug}/submit`、クッキー必須の単語保存だけ。クッキーがあっても `/`、`/events`、`/api/pending`、整数 ID の `/api/submit` はクイズデータを返さない | クッキーは世代の証であり、最新 1 件と連番 ID を開ける通行証にしない。スラッグ画面の送信は現行の `POST /api/submit` をそのまま使わない。`/static`、`/health`、`/mcp` は変えない                         |
| スラッグのデータを返すには、クッキーの世代が一致し、そのスラッグに期限内・未失効の一時キーが 1 つ以上残っていること                                                                                                       | リンクの失効は、そのスラッグのキーをすべて止めたときにデータも止まる。再発行で新しいキーが残っていれば、既にクッキーを持つ利用者は開き直せる。クエリの生キーは入口の一度だけで、以後の取得には要らない |
| 再発行ツールは同じセッションに新しい一時キーを足す。問題は複製しない                                                                                                                                                      | 期限切れのリンクを、会話の側から開き直す。古いキーは期限か個別失効まで残ってよい                                                                                                                       |
| 期限とロックの段数は `quiz_gate.py` の定数                                                                                                                                                                                | プロンプト YAML はモデルと管理画面の YAML 編集から変わる                                                                                                                                               |
| 比較は `hmac.compare_digest`                                                                                                                                                                                              | 管理 API の Bearer と同じ                                                                                                                                                                              |

クッキーは「この世代のパスワードを通った」証です。スラッグの中身は、そのスラッグに生きている一時キーが残っているときだけ返します。ゲート中に問題 JSON を HTML へ埋め込まないでください。パスワード欄は、クエリの一時キーが一致するときだけ返します。

管理 API のパスと文書名は `docs/SCHEMA.md` と `docs/ARCHITECTURE.md` に書き、03 はそれを契約にします。資格情報は 1 文書（ハッシュ、世代、更新時刻、失敗回数、ロック期限）。一時キーは別コレクション（ハッシュ、スラッグ、セッション ID、期限、失効時刻）。生のパスワードと生の一時キーは置きません。

## ルール更新ポイント

- `mcps/dynamic_prompt/docs/SCHEMA.md`: 資格情報、一時キー、失敗回数。SQLite と Firestore の対応。
- `mcps/dynamic_prompt/docs/ARCHITECTURE.md`: ゲート条件、クッキー、管理 API、ゲート中に閉じるパス。
- `mcps/dynamic_prompt/docs/INFRA.md`: `QUIZ_COOKIE_SECRET` はデフォルトなし。`terraform.tfvars` とローカル `.env` の実体はコミットしない（見本は既存の example）。
- `mcps/dynamic_prompt/TOOLS.md`: 送信ツールの URL に一時キーが付くこと、再発行ツール、パスワードは戻り値に無いこと。
- `mcps/dynamic_prompt/src/dynamic_prompt/AGENTS.md`: `quiz_gate.py` と、管理 API にクイズ入口の操作が足さったこと。
- `mcps/dynamic_prompt/src/dynamic_prompt/repo/AGENTS.md`: `RepoBundle` にゲート用の束が足さったこと。

## 計画との差分

期限とロックの段数はプランに数値が無かったので `quiz_gate.py` の定数にした。検証は 1 回の pytest で通したので、進め方の 3 コミットではなく実装一式を 1 コミットにした。詳細は [progress/02-quiz-gate.md](progress/02-quiz-gate.md)。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「リポジトリと `quiz_gate` のテスト」「管理 API」「ルートと静的 UI とツールの URL」の 3 コミット。
- **完了の確認**: 設定済みのとき、一時キーの無い URL は 404 でパスワード欄も出ない。正しいパスワードと有効な一時キーでクッキーが付き、リダイレクト後の URL にキーが残らない。その後の問題取得と送信はスラッグ付き API だけが通り、クッキーがあっても `/api/pending` は問題を返さない。そのスラッグの一時キーをすべて止めるとデータが止まる。パスワード更新で世代が上がり、古いクッキーが拒否される。失敗がロック期限を書き、別プロセスから読める。stdio はキー無しの Step 1 の URL が開く。pytest はエミュレータなしの SQLite で足す分が通る。Firestore の形は契約テストに足す。
