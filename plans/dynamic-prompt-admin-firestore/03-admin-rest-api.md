---
type: Plan Step
status: implementing-done
---

# Step 3: 管理 REST API

> Firestore には依存しない。管理 Web（[06-nextjs-admin.md](06-nextjs-admin.md)）が YAML 保存後に呼ぶ。

## やること

MCP プロセスに、設定キャッシュを即時破棄する REST を足す。あわせて設定ソースへ YAML の書き込みメソッドを足す。トークンが無い環境ではルートを出さない。

## 読むべきファイル

**ルートの差し込み位置（優先度: 高）**

- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/main.py` — Starlette の `routes` と、MCP アプリを `Mount("/")` している箇所。管理ルートはマウントより前に置く
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/config.py` — `config_store.reload()` の有無と、再読込が失敗したときの挙動

**書き込みの既存キー組み立て（優先度: 高）**

- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/config_source.py` — `ConfigSource`、`LocalConfigSource`、`GCSConfigSource._key`。読み込み側のキー規則を書き込みでも使う

**既存の HTTP テストの書き方（優先度: 中）**

- Grep: `ASGITransport` または `TestClient` — `src/dynamic_prompt/tests/`。無ければ httpx の ASGI 転送で新規に書く

## 触るファイル

### 新規

- `mcps/dynamic_prompt/src/dynamic_prompt/admin_api.py` — `GET /admin/api/health`、`POST /admin/api/reload-config`、`build_admin_routes()`
- `mcps/dynamic_prompt/src/dynamic_prompt/tests/test_admin_api.py`
- `mcps/dynamic_prompt/src/dynamic_prompt/tests/test_config_source_write.py` — ローカルの書き込み。GCS の実バケットは叩かない

### 変更

- `mcps/dynamic_prompt/src/dynamic_prompt/main.py` — `build_admin_routes()` をルート列に展開
- `mcps/dynamic_prompt/src/dynamic_prompt/config_source.py` — `write_text(relative_path, text)`。ローカルは親ディレクトリを作って UTF-8 で書く。GCS は `application/yaml` でアップロード
- `mcps/dynamic_prompt/src/dynamic_prompt/AGENTS.md` — `admin_api.py` を地図に足す

## 決定事項・注意点／落とし穴

| 決定                                                                                                                          | 理由                                                                                                            |
| ----------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| 認証は `Authorization: Bearer` と環境変数 `MCP_ADMIN_TOKEN` の比較。比較は `hmac.compare_digest`                              | 管理 Web だけが知る共有秘密。タイミング差でトークンを探られないようにする                                       |
| トークン未設定のとき `build_admin_routes()` は空リストを返し、起動ログに警告を出す。リクエスト時に 503 へ落とす実装にはしない | 本番にトークンを入れ忘れるとルートごと無い、という失敗の仕方にする。04 でトークンを載せるまで本番の面は増えない |
| トークン不一致・Bearer 欠落は 401。`reload` 成功は 202、失敗は 500 で本文に理由                                               | 管理 Web が成否を分岐できる最小の契約                                                                           |
| `X-User-Email` があればログに出す。認可の判定には使わない                                                                     | 誰が破棄を依頼したかの痕跡。認可の正本は Bearer                                                                 |
| 管理ルートは `Mount("/", app=mcp_app)` より前                                                                                 | 後ろだと MCP 側が先に吸う                                                                                       |
| GCS の結合テストは書かない                                                                                                    | ローカルの `write_text` とキー組み立ての単体で足りる。実バケットは 06 の手動確認で見る                          |

## ルール更新ポイント

- `mcps/dynamic_prompt/src/dynamic_prompt/AGENTS.md`: 管理ルートは `MCP_ADMIN_TOKEN` があるときだけ載る、と書く。
- `mcps/dynamic_prompt/.env.example`: `MCP_ADMIN_TOKEN` の見本行を足す（実値はコミットしない）。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「admin ルートと main への接続」「`write_text` とテスト」の 2 コミット。
- **完了の確認**: トークン未設定でルートが空。Bearer 無しと不一致は 401。一致した health は 200、reload は `config_store.reload()` を呼び 202。`TRANSPORT=http` で手動でも同じことを見る。

## 計画との差分

配線の正本が `docs/ARCHITECTURE.md` なので、管理ルートと `write_text` をそこにも書いた。`tests/AGENTS.md` に新しいテストを足した。レスポンス本文は health が `{"status":"ok"}`、reload 成功が `{"status":"reloaded"}`、失敗と 401 は `{"error":...}`。詳細は [progress/03-admin-rest-api.md](progress/03-admin-rest-api.md)。
