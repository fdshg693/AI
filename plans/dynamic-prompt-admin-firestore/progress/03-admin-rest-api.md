# Step 3 の実装メモ

## 入っているもの

- `admin_api.py`。`GET /admin/api/health`、`POST /admin/api/reload-config`、`build_admin_routes()`
- `main.py` の HTTP ルート列で、`Mount("/")` より前に展開
- `ConfigSource.write_text`。ローカルは親ディレクトリを作って UTF-8。GCS は `application/yaml` で、キーは `_key`（読み込みと同じ）
- テスト `test_admin_api.py`、`test_config_source_write.py`
- `.env.example` の `MCP_ADMIN_TOKEN`（コメントのみ。実値は無し）

## 実装中の判断

- 本文は JSON。health 成功は `{"status":"ok"}`（MCP の `/health` は `{"status":"healthy"}` のまま）。reload 成功は `{"status":"reloaded"}`。401 と 500 は `{"error":...}`。500 の `error` は例外メッセージ。
- `X-User-Email` は認可に使わない。uvicorn の既定ログ設定は `dynamic_prompt` ロガーの INFO を出さないので、ヘッダがあるときだけ WARNING で残す。
- Bearer スキームの大文字小文字は区別しない。比較は `hmac.compare_digest`。
- 管理ルートは HTTP の `main()` だけで組み立てる。stdio では警告もルートも出ない。

## 検証

- `test_admin_api.py` と `test_config_source_write.py` は 11 件成功。既存の `tests/` は 152 件成功（Firestore エミュレータは未設定のため sqlite のみ）。
- `TRANSPORT=http`、`127.0.0.1:8091`。トークン未設定では起動ログに警告が出て `GET /admin/api/health` は 404。`GET /health` は 200。
- トークン設定時、Bearer 無しと不一致は 401。一致した health は 200。`POST /admin/api/reload-config` は 202。`X-User-Email` がプロセスログに出る。確認後にプロセスは止めた。

## 完了記録

Step 3 の範囲（管理 REST、`write_text`、地図と `.env.example`）を完了した。検証は上記。計画との差分は、`docs/ARCHITECTURE.md` と `tests/AGENTS.md` を追加で更新したこと、レスポンス本文の形、アクターログを WARNING にしたこと。本番の Cloud Run は変えていない。コミットはしていない。
