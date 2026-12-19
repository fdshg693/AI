---
type: Plan Step
status: implementing-done
---

# Step 5: `mac` での確認と引き渡し

## やること

1. `mac` で文書だけを見て設定し、`skill-tools doctor` の必須の不足をゼロにする。詰まったところは文書・doctor を直す。
2. 実際に届いていることを確かめる。
3. settings-multi-host の作業者へ渡す依頼文を確定し、ユーザーに渡す。

### 実際に届いていることの確認

| 対象              | 確かめること                                                                                      |
| ----------------- | ------------------------------------------------------------------------------------------------- |
| ai-logs（送信）   | `mac` で `just verify-client` が通る（鍵が無い端末では Claude Code 自身の送信結果だけで判定する） |
| ai-logs           | 新しい Claude Code のセッションのログが Grafana に出る                                            |
| ai-logs（Codex）  | Codex の対話セッションのログが Grafana に出る                                                     |
| agent-log-archive | 定期実行が 1 回以上成功し、`just search` で `mac` の会話が見つかる                                |
| agent-mailbox     | `agent-mailbox inbox` が成功し、Codex でも受信フックが動く                                        |
| doctor            | 送信設定を 1 つ消すと `missing` になり、戻すと `ok` になる                                        |

### 依頼文（案）

> 各端末で AI リポジトリの仕組みが働く状態にしてください。
>
> 1. このリポジトリの `origin/main` に、`skill-tools/apply.py` の修正（skill-tools 0.20.0 の新しいコマンド名への対応）が入っていることを確かめる。入っていなければ先に `mac` の clone から入れる。続けて、各端末で AI リポジトリを最新にし、`skill-tools --version` が 0.21.0（doctor に対応した版）以上であることを確かめる。
> 2. `hosts/<端末>/skill-tools/skill-tools.yaml` に `doctor.profile: owner` を足して反映する。`skill-tools` の更新より先に反映しない（古い版は設定を読めず、全コマンドが止まる）。次に AI リポジトリの `docs/integrations/device-setup.md` を読み、`skill-tools doctor` を実行する。
> 3. `missing` を直す。「本人が行う」と付いた項目は、手順を示してユーザーに頼む。
> 4. その端末で使わないものは、`hosts/<端末>/skill-tools/skill-tools.yaml` の `doctor.skip` に `<項目の id>: <理由>` の形で書く。
> 5. `skill-tools/apply.py --apply` の最後に `skill-tools doctor --exit-code` を実行し、不足があれば失敗として終わらせる。
> 6. `settings.json` を同期する端末（`lenovo-windows`・`gmktec-wsl`）では、ai-logs の送信設定を AI リポジトリの手順で Claude Code の管理者設定に入れ、`~/.claude/settings.json` からは消す（管理者権限が要るので本人が行う）。CLI と VS Code 拡張の両方からログが届くこと、`SYNC` の後も残ること、`--pull` でトークンがリポジトリに入らないことを確かめる。コマンドは `just env-install managed` で、Windows と WSL はそれぞれの中で実行する。残った `settings.json.ai-logs.bak` は消す。`lenovo-wsl` の `claude` の pair を有効にするときも、先に同じことをする。
> 7. `hosts/lenovo-windows/env.yaml` に残っている古い `OTEL_*`・`CLAUDE_CODE_ENABLE_TELEMETRY` の定義を消す（今は `settings.json` に入れる方式）。
>
> 完了の条件: 全端末で `skill-tools doctor --exit-code` が 0 で終わり、「`owner` でないので調べなかった」項目が 0 件。

## 読むべきファイル・実行推奨Grep

**先方の運用に合わせるため（優先度: 高）**

- 読む: `~/C/settings-multi-host/AGENTS.md`、`skill-tools/README.md`、`skill-tools/apply.py`、`docs/hosts.md`、`docs/wsl.md` の「settings.json を有効にする前に」
- 読む: `~/C/settings-multi-host/plans/`（`origin/main` の `wsl-env-sync`・`env-unification`）— 環境変数の配り方が変わる予定

**重なる作業を確かめるため（優先度: 中）**

- 読む: `plans/agent-mailbox/06-rollout.md` — 端末の登録とスキル・フックの導入はこちらが進めている

## 触るファイル

### 変更

- `docs/integrations/device-setup.md`・`registry/device-setup.yaml` — 実機で分かった修正。依頼文の確定版は文書の「別のリポジトリから使う」節に置く
- `tools/skill-tools/`・`infra/` — 見つかった不具合だけ

## 決定事項・注意点／落とし穴

| 決定                                                       | 理由                                                             |
| ---------------------------------------------------------- | ---------------------------------------------------------------- |
| settings-multi-host の変更はこのプランに含めず、依頼で渡す | 先方の規則とプランに沿って、その作業者が進める                   |
| `mac` で通してから他の端末に広げる                         | 手順の誤りを 1 台で直しきる                                      |
| 強制は `apply.py` の終了コードで行い、自動修復はしない     | 端末への書き込みは利用者が頼んだときだけ、という先方の規則を守る |

注意点:

- `mac` の settings-multi-host は `origin/main` と分岐していて（先行 2・遅れ 6）、未コミットの変更もある。`apply.py` の修正もこの未 push 分にだけある。先方の作業を始める前に、取り込みと push が要る。
- 端末は 4 台（`mac`・`lenovo-windows`・`lenovo-wsl`・`gmktec-wsl`）。`gmktec-wsl` でも agent-mailbox を使う（2026-12-19 にユーザーが決定）。導入は `../agent-mailbox/06-rollout.md` で行う。
- agent-log-archive は会話の全文を Azure に上げる。新しい端末で始める前に、対象のツールとプロジェクトに問題が無いかをユーザーに確認する。
- `mac` の Codex は `SessionStart` の `agent_mailbox` を信頼した記録が無い（2026-12-19）。ユーザーに `/hooks` で信頼してもらう。
- 管理者設定は公式ドキュメントでしか確かめていない。最初の 1 台で届くことを見てから次の端末へ広げる。
- 送信の開始・定期実行の登録・トークンの入力は、ユーザーの了承を得てから行う。

## 実行中に判明した変更

- Step 1 の結果で、Codex の確認、管理者設定への移行（依頼文の 6）、`mac` の Codex のフックの信頼を足した。

- Step 3 の結果で、次を足した。
  - Codex 0.166.0 の送信は手元の平文の受け口でだけ確かめた。TLS の受け口へは、ユーザーの了承を得てここで初めて送る。
  - `mac` には VM への SSH 鍵も Terraform の状態も無い（2026-12-19）。`just logs`・`tunnel`（Grafana）は使えないので、届いたことは鍵のある端末で見る。
  - 管理者設定の書き込みは Linux（コンテナ）でだけ確かめた。Windows は `icacls` の権限付けも含めて未検証なので、最初の 1 台で `/status` まで見る。`infra/ai-logs/docs/client-setup.md` の「未検証」の記述も、結果に合わせて直す。
  - Windows での `just env-install`（既定の Windows＋WSL）も書き直し後は未実行。最初に通して確かめる。

- Step 4 の結果で、依頼文の版（0.21.0）と `doctor.skip` の書き方を確定した。`mac` に `doctor.profile: owner` を付けると、必須の不足は 5 件（`ai-logs-claude`・`ai-logs-codex`・`agent-log-archive`・`agent-mailbox`・`codex-hook-trust`）。`mac` のグローバル設定にはまだ書いていないので、最初に書く。WSL と Windows での doctor は自動テストだけで、実機では未確認。

- `mac` の確認は完了し、必須の不足は 0 件（[progress](progress/05-implementation-notes.md)）。依頼文の確定版は `docs/integrations/device-setup.md` の「別のリポジトリから使う」。端末ごとの補足と一緒にユーザーへ渡した。

## ルール更新ポイント

- `maintenance/docs/device-setup.md` — 実機で分かった、確かめ方の落とし穴

## 進め方

- **実行主体**: メインのエージェントとユーザー。
- **TODO化**: 「`mac` の不足をゼロにする」「届いていることの確認」「依頼文を渡す」の 3 項目。
