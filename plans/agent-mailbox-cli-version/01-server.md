---
type: Plan Step
status: implementing-done
---

# Step 1: サーバーが CLI の版を宣言し、古すぎる CLI を拒否する

## やること

`/api/device/*` の応答に最低版と推奨版を付け、最低版より古い CLI の呼び出しを、処理の前に 426 で断る。契約は[概要](00-overview.md#サーバーと-cli-の契約)。

## 読むべきファイル・実行推奨Grep

**認証と応答の流れを確認するため（優先度: 高）**

- 読む: `infra/agent-mailbox/lambda/handler.py` — `_dispatch`・`_authenticate`・`_response`・`lambda_handler`
- 読む: `infra/agent-mailbox/lambda/errors.py` — エラーの形
- 読む: `infra/agent-mailbox/AGENTS.md` — 認証とログの禁止事項

**テストの書き方を確認するため（優先度: 中）**

- 読む: `infra/agent-mailbox/tests/helpers.py` — `Api.raw` は今、応答のヘッダーを返さない
- 読む: `infra/agent-mailbox/tests/test_auth.py` — 未認証の呼び出しの検査

**ヘッダーが届く経路を確認するため（優先度: 中）**

- Grep: `origin_request_policy` in `infra/agent-mailbox/terraform/site.tf` — `Managed-AllViewerExceptHostHeader` が `User-Agent` も渡す。Terraform の変更は要らない見込み

## 触るファイル

- 新規: `infra/agent-mailbox/lambda/versions.py` — 最低版・推奨版の定数（この時点ではどちらも `0.1.0`）、`User-Agent` の解釈、比較、拒否
- 新規: `infra/agent-mailbox/tests/test_versions.py`
- 変更: `infra/agent-mailbox/lambda/handler.py` — 認証の直後に版を検査し、応答にヘッダーを付ける
- 変更: `infra/agent-mailbox/tests/helpers.py` — `User-Agent` の指定と、応答ヘッダーの確認ができるようにする（`scripts/dev_server.py` も使うので、既存の呼び方は変えない）
- 変更: `infra/agent-mailbox/README.md` — 「API」にヘッダー、「エラー」の表に 426、「端末側の設定」に CLI の更新
- 変更: `infra/agent-mailbox/AGENTS.md` — 版を上げる規則

テストで確かめること:

- 最低版より古い・同じ・新しい版、`0.10.0` と `0.9.0` の大小
- フックの `User-Agent`、ヘッダー無し、崩れた版は拒否しない
- 拒否したとき、依頼が作られず、既読や着手の状態も変わらない（認証が更新する `last_used_at` は変わってよい）
- 認証済みの応答には、成功でもエラーでもヘッダーが付く。`_authenticate` が返す 400・401・403 と `/api/ui/*` には付かない
- 推奨版が最低版以上である

## 決定事項・注意点

- **検査は認証の後。** 未認証の呼び出しには今までどおり 401 だけを返す。
- **ヘッダーを付けるには、認証を通ったことを `lambda_handler` まで伝える必要がある。** 応答はそこで作られ、今は認証の結果を知らない。想定外の例外による 500 にも付ける。
- **本文の検査や経路の照合より前に断る。** 古い CLI の形が崩れた要求に、400 ではなく更新の案内を返すため。
- **ステータスは 426。** CLI は 429 と 5xx を送り直すので、それ以外にする。401・403 は、フックと CLI がトークンの問題として扱うので使わない。
- **`message` だけで更新できるようにする。** 0.1.0・0.2.0 は `message` を 1 行にして表示するだけなので、今の版・必要な版・clone から入れた場合と GitHub から入れた場合の更新方法（[Step 2](02-cli.md#決定事項注意点)）を 1 行に収める。発行済みの URL は書かない。
- README の「端末側の設定」を変えるが、端末に要る設定は増えないので `registry/device-setup.yaml` は変えない。
- 版の検査は案内のためで、防御ではない。`User-Agent` は偽れる。
- API Gateway が返す 429 などにはヘッダーが付かない。CLI は、無いのを普通のこととして扱う。

## ルール更新ポイント

`infra/agent-mailbox/AGENTS.md` に「CLI の版」節を足す。

- 推奨版は、端末に入れてほしい機能や修正が CLI に入ったときだけ上げる。最低版は、古い CLI では誤動作するか、互換の無い API の変更をするときだけ上げる。
- どちらも、その版の CLI が `AI-tools` の `main` に入り、タグができてから反映する。先に上げると、更新できない端末が警告か拒否を受け続ける。
- 受信フックを版で拒否しない。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 1 項目（`infra` の 1 コミット）。`just test` が通れば完了。`just plan`・`just apply` は Step 3 まで行わない。
