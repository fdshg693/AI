# Step 2 実装記録

- `config.example.toml` と `util/config.py` を新設し、3 ランナーを共通カタログと実行上限へ移行した。旧 `util/models.json` は当環境に存在しなかったため、既存文書に記載された SDK エイリアスを見本に採用した。
- SDK 呼び出しを共通化し、タイムアウト・例外を含めて JSON Lines に実行情報を保存する。`is_error=True` は失敗として扱う。
- `anyio` を直接依存に追加したため `uv.lock` を更新した。
- 検証: util の unittest 4 件、todo_detail_runner の unittest 25 件、プラン lint 成功。API への実呼び出しは行っていない。
