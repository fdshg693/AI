---
type: Plan Step
status: implementing-done
---

# Step 2: `fastmcp` 4 系への更新

## やること

`uv.lock` の `fastmcp` を 3.4.6 から 4 系へ上げ、テストする版を公開中の版とそろえる。4 系で失敗するテスト 2 件の原因を直す。

## 計画との差分

詳細は [progress/02-fastmcp-4.md](progress/02-fastmcp-4.md)。

- 公開中のサービスで、言語が消える不具合が起きていた。直したが、**まだデプロイしていない**（[Step 3](03-pin-artifacts.md)）。
- 直し方の候補 1（呼び出し方を変えずにセッション状態を使う）は成り立たなかった。ユーザーの決定で候補 2（言語を各ツールの引数にする）にした。
- `memo` は「壊れていない」という見込みと違い、HTTP の新しいプロトコルで `switch_user` がエラーを返した。これも直した。
- `grepapp`・`mslearn` の `tools` コマンドが、`mcp` 2 系の属性名の変更で落ちるので直した（計画に無かった `tools` の変更）。

## 読むべきファイル

- 優先（言語が消える原因）: [`session.py`](../../mcps/dynamic_prompt/server/src/dynamic_prompt/session.py)、`tools/instruction.py` の `determine_language`、`server/tests/test_caller_scope.py` の `TestLanguagePerConnection`、`docs/ARCHITECTURE.md` の `_Session` の説明
- 外部の情報: `fastmcp` 4 の移行ガイドとセッション状態の文書（`https://gofastmcp.com/servers/sessions`）。`web-lookup` スキルで取る
- `memo`: `src/memo/server/mcp/logging_middleware.py`、`src/memo/tests/test_mcp_client.py` の `test_audit_log_debug_includes_initialize`

## 触るファイル

- `mcps/dynamic_prompt/pyproject.toml`、`mcps/memo/pyproject.toml` — `fastmcp>=4.2,<5`
- `mcps/dynamic_prompt/server/src/dynamic_prompt/session.py` と、言語を読む側のツール（方式による）
- `mcps/dynamic_prompt/server/tests/test_caller_scope.py`、`mcps/memo/src/memo/tests/test_mcp_client.py`
- 言語をどの単位で覚えるかの説明 — `mcps/dynamic_prompt/` の `README.md`・`TOOLS.md`・`docs/ARCHITECTURE.md`・`docs/INFRA.md`、`server/src/dynamic_prompt/` と `server/tests/` の下の `AGENTS.md`
- `uv.lock` — `fastmcp`・`mcp` と、それに伴うものだけを上げる

## 決定事項・注意点／落とし穴

- **最初に、公開中のサービスで起きているかを確かめる。** ふだん使うクライアントで `determine_language` のあとに `get_instruction` を呼ぶ。起きていれば、ユーザーに伝えてこのステップを最優先にする。
- 失敗の原因は、言語を接続（`ServerSession`）に紐づけていること。`Context.set_state` も同じ理由で使えない（4.2.10 の説明で確認）。
- 直し方の候補は 2 つ。1 を先に検討し、使っているクライアントで動かなければ 2 にする。2 はツールの使い方が変わるので、ユーザーに確認する。
  1. `fastmcp` 4 のセッション状態を使う。呼び出し方は変わらない見込み
  2. 言語を各ツールの引数にする。状態を持たないので確実だが、毎回渡す必要がある。`prompts/instructions.yaml` も変わり、GCS への反映（`cloud:prompts:upload`）が要る
- 利用者ごとに言語を保存する方式は採らない。同じ人が並行して別の言語を使うと混ざる（今の「接続ごと」の仕様が防いでいること）。
- Cloud Run は最小 0・最大 1 インスタンスなので、使わない間に止まるとメモリの状態は消える。状態をサーバーに持つなら、停止で消えてもよいかを決める（今の版でも消える）。
- テストは、古いプロトコル（`Client(..., mode="legacy")`）と既定の両方で行う。実際のクライアントがどちらを使うかは選べない。
- `memo` の失敗は、新しいプロトコルに `initialize` が無いことによる。機能は壊れていないと見られるので、監査ログに何を残したいかを確かめてテストを直す。
- `openai` は一緒に上げない。
- `awsdocs`・`gdevdocs`・`mslearn` のテストは 4.2.10 で通った。`grepapp` はテストが無いので、実際に 1 回検索して確かめる。

## ルール更新ポイント

無し。プロトコルと状態の関係は `ARCHITECTURE.md` に書く。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 「公開中の状態の確認」「言語の保持の修正」「`memo` と `uv.lock`」の 3 つ。
- **完了条件**: 全メンバーのテストが、`fastmcp` 4 系のロックで通る。デプロイは Step 3 でまとめて行う。ただし、公開中で起きていたら、ユーザーの了承を得て先にデプロイする（今の Dockerfile でも 4 系が入る）。新しい版に切り替わったかの確かめ方は [Step 3](03-pin-artifacts.md) の注意点を見る。
