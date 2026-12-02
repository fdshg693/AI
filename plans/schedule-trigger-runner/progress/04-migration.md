# Step 4 既存設定の移行と運用確認

## 今回の完了記録

- 各 README と設定例を更新した。旧 PowerShell ジョブからの移行、試行 DB とログを維持した切替・復旧、固定コマンド・トリガー引数・Docker 単体の実行例を記載した。
- macOS arm64 の一時ディレクトリで、旧版（workflow の `924d7e1`）でタスク登録と試行記録を作り、新版へ切り替えて旧版へ戻した。`schtasks` と `gh` はスタブを使用した。同じ名前と 15 分周期で再登録し、`sync --dry-run` では登録状態が変わらないことを確認した。
- macOS の PowerShell で旧形式と新形式を手動実行し、空白・日本語・引用符を含む引数と終了コード 23 を確認した。登録用コマンドの引数を macOS 上で再現し、コマンドを編集すると同期せずに次回起動でジョブ名と UTC の起動時刻が渡ることを確認した。
- 新版の監視で試行済みの ISSUE をスキップし、新しい ISSUE のリポジトリ名・番号と成功結果を同じ DB・ログディレクトリに保存した。旧版へ戻した後も旧・新両方の試行記録が残り、両 ISSUE を再実行しなかった。
- Docker Desktop で `claude-docker:local` をビルドした。Docker 結合を含む 3 パッケージの pytest は 121 件成功、Windows 専用 1 件スキップ。Docker は実イメージと SDK を使用し、Anthropic 応答はテスト用に差し替えた。YAML・TOML の設定例を読み込み、ISSUE 引数の解決も確認した。
- 計画との差分として、Windows 実機と GitHub テスト用リポジトリでの検証はユーザーの指示で保留した。

```sh
CLAUDE_DOCKER_TEST=1 uv run --locked pytest --import-mode=importlib workflow/schedule/ai-schedule/tests workflow/schedule/issue-agent/tests workflow/claude-docker/tests
```

## 完了記録

- 完了範囲: 上の今回の完了記録のとおり。残りの確認項目（Windows 実機での登録・起動、テスト用リポジトリでの PR・返信）は automation-restructure の 05 に引き継ぎ、そこで完了扱いにした（2026-11-30）。
- 検証: 上記のとおり。引継ぎ先でも実機確認は行わず、`workflow/automation/README.md` の「macOS での確認手順」「Windows 実機の確認項目」に手順と未確認の状態を残した。
- 計画との差分: Windows 実機と GitHub テスト用リポジトリでの検証は未実施。
