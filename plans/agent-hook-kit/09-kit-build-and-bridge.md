---
type: Plan Step
---

# Step 9: ビルドと Kilo の橋渡しを補う

> [08-kit-types.md](08-kit-types.md) の続き。型以外で、既存のフックがキットに載らない理由を無くす。

## やること

キットの型で書いたフック（`module` のフック）が、旧来のフックと同じ条件でビルドでき、動くようにする。

| 今できないこと                                                          | 要るフック                                                                                     |
| ----------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| 標準以外のライブラリの宣言（PEP 723、`uv-project`）                     | `skill_usage_tracker`（`yaml`）、`recommend_skills`（`yaml`・`aim_cli`）                       |
| 成果物を、フックではないコマンドとして起動する（`--popup`・`--sound`）  | `stop_alert`                                                                                   |
| Kilo: ルートのセッション ID と cwd を親へたどって渡す                   | `notify`                                                                                       |
| Kilo: idle のときに、最後の応答の本文を渡す                             | `notify`                                                                                       |
| Kilo: `session.created`・`updated`・`deleted` を、情報と PID 付きで渡す | `agent_sessions`・`notify`。削除された後はセッションを取得できないので、イベントの中身から作る |
| Kilo: 人に聞けない実行（`kilo run`）かどうかを渡す                      | `agent_mailbox`                                                                                |

## 読むべきファイル・実行推奨Grep

**外部ライブラリの扱いを広げるため（優先度: 高）**

- 読む: `agent-compat/hooks/agent-hook-kit/agent_hook_kit/build/{hook_specs,kit_hooks,builder,inliner}.py`
- Grep: `PEP 723|project_imports|uv-script|uv-project` を同じフォルダに — 旧来の入口だけに許している検査

**Kilo の橋渡しの約束を合わせるため（優先度: 高）**

- 読む: `agent_hook_kit/kilo/bridge.ts` と、旧来の `agent-tooling/agent_tooling/adapters/kilo/*.ts` 4 本 — 旧来の側だけが持つ処理
- 読む: `agent-tooling/tests/kilo/notify.test.mjs`・`agent_mailbox.test.mjs`

## 触るファイル

### 変更

- `agent-compat/hooks/agent-hook-kit/agent_hook_kit/` の `build/`、`kilo/bridge.ts`・`kilo/adapter.py`・`kilo/payloads.py`、`runtime.py`
- 同 `tests/`（`test_build.py`・`test_kit_hooks.py`・`test_kilo_bridge.py`・`tests/kilo/bridge.test.mjs`）、`README.md`・`AGENTS.md`・`CHANGELOG.md`

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                          | 理由                                                                                                                                                                 |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 標準ライブラリだけの原則は既定のまま。外部ライブラリは `hook.yaml` と PEP 723 に宣言した分だけ通す                                                                            | 旧来の検査と同じ基準。配布するフックが、知らないうちに依存を持たない                                                                                                 |
| コマンドとしての起動は、フックの実行部とは別の入口にし、引数で分ける。標準出力と終了コードはそのまま使える                                                                    | 本体の `if __name__ == "__main__":` は 1 ファイル化で落ちる。フックの実行部は、標準出力を標準エラーへ回し、常に 0 で終わる。`--sound` は結果を表示して 0 か 1 を返す |
| 橋渡しの追加の問い合わせ（親の探索、最後の応答）は、その項目を使うフックだけで行う。使う項目は関数の登録で宣言し、ビルドが `.ts` に書く。宣言せずに読むとテストでエラーになる | 全フックに入れると、発言やツールのたびに Kilo への問い合わせが増える                                                                                                 |
| バスのイベントは、届いた順に 1 つずつ処理し、Kilo を待たせない（今の橋渡しの形を保つ）                                                                                        | 許可待ちの通知より、返答による消去が先に動くと、通知が残る                                                                                                           |

- 落とし穴: `module` のフックは、ビルド中に import される。`aim_cli` は今も関数の中で import しているので、その形を保つ。`yaml` はビルドの環境（extra の `build`）にある。
- 落とし穴: 橋渡しは Python を 15 秒で打ち切る。`stop_alert` は今は待たずに起動して打ち切りも無いので、長い `alert.wav` が途中で切れないようにする。
- 落とし穴: `agent_sessions` の旧 TS は同期で起動し、PID に Kilo 本体の `process.pid` を渡している。橋渡しから渡さないと、Python の側では分からない。
- 落とし穴: `session.idle`（旧 `stop_alert`）と `session.status` の idle（橋渡し）は別のイベント。二重に数えない。

## ルール更新ポイント

- `agent-compat/hooks/agent-hook-kit/AGENTS.md`「ビルドの契約」（外部ライブラリの宣言、コマンドの入口）と、Kilo の橋渡しが渡す項目

## 作業単位

- [ ] `module` のフックで、宣言した外部ライブラリと `runner` を使えるようにする
- [ ] フックではないコマンドの入口
- [ ] Kilo の橋渡しに、ルートのセッション・最後の応答・作成と削除・PID・人に聞けない実行を足す

## 進め方

- **実行主体**: メインのエージェント。`bridge.ts` を変えたら、`AGENTS.md` にある型検査（`tsc --noEmit --strict`）も流す。
