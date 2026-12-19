---
type: Plan Step
status: ready
---

# Step 1: 各ツールの注入方法と AWS の制約の事前調査

## やること

実装の分岐になる未確認の点を調べ、結論を Step 2〜5 の本文に反映する。立案時に確かめた点は「調査結果」に書いてある。

## 調査観点

**エージェント側（Step 5 の前提）**

| 観点                     | 確かめること                                                                                                                                 | 調べ方                                                                |
| ------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| ヘッドレス判定（Claude） | フックのプロセスに届く `CLAUDE_CODE_ENTRYPOINT` の値（CLI・VS Code・`-p`・Agent SDK）。`CLAUDE_CODE_SESSION_ATTENDED` の意味と、頼ってよいか | `claude-code-docs` スキルと、環境変数名だけを記録する一時フックの実測 |
| ヘッドレス判定（その他） | `codex exec`・`agy -p`・`kilo run` を見分ける値の有無                                                                                        | 各 docs スキル、実測                                                  |
| Codex                    | `SessionStart` の `additionalContext` と `systemMessage` の見え方、`source` の matcher                                                       | `codex-hooks` スキル                                                  |
| Antigravity              | `invocationNum` が会話で 1 回だけ 0 になるのか、ユーザーの入力ごとに 0 へ戻るのか                                                            | `antigravity-docs` スキル、実機                                       |
| Kilo                     | ルートセッションの最初の入力に 1 回だけ文脈を足す方法（`chat.message` か `experimental.chat.system.transform`）                              | `kilo-plugin-writer` スキル                                           |

**AWS 側（Step 2・4 の前提）**

| 観点               | 確かめること                                                                                                                                                          |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 料金               | 東京リージョンの HTTP API・Lambda・DynamoDB・CloudFront・Cognito の、想定利用（1 日数百リクエスト、1 ユーザー）と、ステージの流量制限の上限まで叩かれ続けた場合の月額 |
| Cognito            | 1 ユーザー・TOTP 必須・マネージドログインに要るプランと、その無料枠。パブリッククライアント（PKCE）のトークン更新                                                     |
| JWT オーソライザー | Cognito のアクセストークンは `aud` を持たず `client_id` を持つ。HTTP API の audience 検証が `client_id` で通ることを公式の記述で確かめる                              |

## 調査結果

立案時（2026-12-19）に確かめた点:

- **Claude Code**: `SessionStart` は matcher `startup`・`resume`・`clear`・`compact`・`fork` を持ち、`hookSpecificOutput.additionalContext` で AI に、`systemMessage` でユーザーに渡せる。どちらも 1 つ 10,000 文字が上限（同梱の `claude-code-docs`）。AI は最初の入力があるまで話せないので、「すぐ知らせる」は `systemMessage` が担う。
- **Codex**: `SessionStart` は共通の JSON 出力（`systemMessage` を含む）に対応し、matcher は `startup`・`resume`・`clear`・`compact`（同梱の `codex-hooks`）。
- **Antigravity**: 開始イベントが無い。既存の `agent_sessions` は `PreInvocation` の `invocationNum == 0` を開始とみなし、注入は `injectSteps` で行う。
- **Cognito**: プランは Lite・Essentials・Plus の 3 つで、新規の既定は Essentials。マネージドログインは、MFA を必須にすると登録画面も出す。[機能プラン](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-sign-in-feature-plans.html)・[MFA](https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-settings-mfa.html)
- **HTTP API**: ステージの既定とルートごとに流量制限を設定できる。[Throttling](https://docs.aws.amazon.com/help-panel/apigateway/latest/console/http-throttling.html)
- **CloudFront**: API Gateway をオリジンにするときは、管理ポリシー `AllViewerExceptHostHeader` を使う（`Authorization` などのヘッダは渡り、`Host` はオリジンの名前になる）。[管理ポリシー](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/using-managed-origin-request-policies.html)
- **DynamoDB**: `TransactWriteItems` のクライアントトークンによる冪等性は 10 分だけ有効。[トランザクション](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html) それより長い再送は、依頼・返信の ID の重複で防ぐ。

残りの結果は、このステップの実行時に「要約＋参照 URL」で書き足す。

## 進め方

- **実行主体**: メインのエージェント。AWS は `web-lookup` スキルの `aws`、各ツールは同梱の docs スキルを先に使い、実機の確認だけを最後にまとめる。
- **TODO化**: 「エージェント側」「AWS 側」の 2 項目。後続ステップの本文を直してから完了にする。Kilo を外すかどうかはここで決め、ユーザーに伝える。
