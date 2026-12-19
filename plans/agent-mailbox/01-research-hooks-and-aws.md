---
type: Plan Step
status: implementing-done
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
- **Antigravity**: 立案時は「開始イベントが無い」としていたが誤り。下の実行時の結果を正とする。
- **Cognito**: プランは Lite・Essentials・Plus の 3 つで、新規の既定は Essentials。マネージドログインは、MFA を必須にすると登録画面も出す。[機能プラン](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-sign-in-feature-plans.html)・[MFA](https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-settings-mfa.html)
- **HTTP API**: ステージの既定とルートごとに流量制限を設定できる。[Throttling](https://docs.aws.amazon.com/help-panel/apigateway/latest/console/http-throttling.html)
- **CloudFront**: API Gateway をオリジンにするときは、管理ポリシー `AllViewerExceptHostHeader` を使う（`Authorization` などのヘッダは渡り、`Host` はオリジンの名前になる）。[管理ポリシー](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/using-managed-origin-request-policies.html)
- **DynamoDB**: `TransactWriteItems` のクライアントトークンによる冪等性は 10 分だけ有効。[トランザクション](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html) それより長い再送は、依頼・返信の ID の重複で防ぐ。

実行時（2026-12-19）に確かめた点（実測の条件と値は [progress/01-research-results.md](progress/01-research-results.md)）:

- **Claude のヘッドレス判定**: `CLAUDE_CODE_SESSION_ATTENDED` が `0` ならヘッドレス。端末の対話は `1`、`claude -p` と Python の Agent SDK は `0` だった。`CLAUDE_CODE_ENTRYPOINT` は親プロセスの値を引き継ぎ、VS Code のセッションから起動した `claude -p` でも `claude-vscode` になるので使わない。前者は公式の環境変数一覧に無いため、将来変わりうる。[環境変数](https://code.claude.com/docs/en/env-vars)
- **Codex**: `SessionStart` は**起動した時ではなく、最初の入力を送った時**に動く。`systemMessage` は対話画面に `↳ Hook · …` の 1 行で出て、`additionalContext` はその入力と同じリクエストでモデルに届く。`codex exec` は、`transcript_path` の 1 行目の `payload.source` が `exec`（対話は `cli`、VS Code は `vscode`）。matcher に `fork` が増えた。トランスクリプトの形式は安定した仕様ではない。[Hooks](https://learn.chatgpt.com/docs/hooks)
- **Antigravity**: 会話の開始時に 1 回、最初のモデル呼び出しの前に動く `SessionStart` がある。注入は `injectSteps` の `systemMessage`（`ephemeralMessage` は非推奨）。サブエージェントは `rootConversationId` と `conversationId` の違いで分かる（CLI 1.5.22・App 2.38.0 以降）。ユーザーだけに見せる出力と、`agy -p` を見分ける値は、文書に無い。この Mac に `agy` が無いので実機では未確認。[Hooks](https://antigravity.google/docs/hooks)
- **Kilo**: 外さない。`chat.message` で `output.parts` に `synthetic: true` のテキストを足すと、その入力と一緒にモデルへ届く（7.10.0 で実測）。`client.session.get` で `parentID`（サブエージェント）と `permission` を読め、`kilo run` が作ったセッションは `question` が `deny` になっている。対話画面での見え方は未確認。[プラグイン](https://github.com/Kilo-Org/kilocode/blob/main/packages/plugin/src/index.ts)
- **料金（東京）**: 1 日 300 リクエストで月約 0.05 USD（無料枠を Cognito と CloudFront 以外に使わない計算）。上限まで叩かれ続けた場合は流量制限に比例し、認証で弾かれるリクエストが毎秒 1 件で月約 5.5 USD、毎秒 10 件で約 75 USD。[API Gateway](https://aws.amazon.com/api-gateway/pricing/)・[Lambda](https://aws.amazon.com/lambda/pricing/)・[DynamoDB](https://aws.amazon.com/dynamodb/pricing/on-demand/)・[CloudFront](https://aws.amazon.com/cloudfront/pricing/)
- **Cognito**: Essentials で足りる。直接ログインは月 10,000 人まで期限なしで無料（Plus には無い）。MFA を必須にすると、マネージドログインが TOTP の設定と入力を案内する。[料金](https://aws.amazon.com/cognito/pricing/)・[認証方法](https://docs.aws.amazon.com/cognito/latest/developerguide/authentication-flows-selection-managedlogin.html)
- **トークン更新**: トークンエンドポイントは PKCE のパブリッククライアントに限り、ブラウザから直接呼べる（`Access-Control-Allow-Origin: *`）。更新トークンのローテーションを有効にすると更新のたびに新しい値が返るが、期限は最初のログインから延びない。`ALLOW_REFRESH_TOKEN_AUTH` とは併用できない。[トークンエンドポイント](https://docs.aws.amazon.com/cognito/latest/developerguide/token-endpoint.html)・[更新トークン](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-refresh-token.html)
- **JWT オーソライザー**: `aud` が無いときだけ `client_id` を audience と照合する。Cognito のアクセストークンは、アプリクライアント ID を audience に置けば通る。[JWT オーソライザー](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)

## 実行中に判明した変更

- Step 2: 流量制限の値、Cognito のプラン、形の崩れたトークンの扱いを決めた。
- Step 4: 更新トークンの差し替えと、ログインの期限を足した。
- Step 5: Antigravity を `SessionStart` に変え、会話ごとの印をやめた。ツールごとの判定と出し方の表を足し、`agentflow` の変更は `agy` だけに絞った。
- 概要: Kilo を対象に残し、Codex で知らせる時点を書き直した。

## 進め方

- **実行主体**: メインのエージェント。AWS は `web-lookup` スキルの `aws`、各ツールは同梱の docs スキルを先に使い、実機の確認だけを最後にまとめる。
- **TODO化**: 「エージェント側」「AWS 側」の 2 項目。後続ステップの本文を直してから完了にする。Kilo を外すかどうかはここで決め、ユーザーに伝える。
