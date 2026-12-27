---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  knowledge: done # 知識スキルに、確かめた起動元の値を書く（skills）
  agent-logs: in-progress # agent-compat のプランの Step 1〜4
  agentflow-tags: todo # workflow のプラン
  registry: todo # 登録・端末の設定・導入コマンドを新しい形に合わせる
  other-devices: todo # ほかの端末の切り替え
  agent-logs-read: todo # agent-compat のプランの Step 5
  infra: todo # infra のプラン
  wrap-up: todo
---

# agent-logs の送受信への移行 実装プラン（親プラン）

## やること

会話ログの保管を、`infra/agent-log-archive` のスクリプトから `agent-logs` CLI へ移す。端末の情報・起動元・タグを付けて上げ、ほかの端末の分も取れるようにする。`infra` は保管先を用意するだけにする。

実装の内容は各リポジトリのプランにある。ここには順序と、アンブレラと `skills` の小さな変更だけを書く。

| 順  | リポジトリ   | プラン                                       | 次へ進む条件                                      |
| --- | ------------ | -------------------------------------------- | ------------------------------------------------- |
| 1   | skills       | このプランの knowledge                       | 知識スキルをコミットした                          |
| 2   | agent-compat | `plans/agent-logs-remote` の Step 1〜2       | タグの書式と、専用 home の読み取りが決まった      |
| 3   | workflow     | `plans/agentflow-session-tags.md`            | agentflow のセッションがタグで絞れる              |
| 3   | agent-compat | 同 Step 3〜4（3 の workflow と並行してよい） | この Mac の `push` が、スケジューラーから成功した |
| 4   | umbrella     | このプランの registry・other-devices         | 全端末で `push` が成功した                        |
| 5   | agent-compat | 同 Step 5（4 と並行してよい）                | 検索の索引の要否が決まった                        |
| 6   | infra        | `plans/agent-log-archive-storage-only.md`    | スクリプトを消した                                |

## 読むべきファイル・実行推奨Grep

- 優先: `registry/device-setup.yaml` の `agent-log-archive` と `agent-mailbox` の項目、`maintenance/docs/device-setup.md`
- 優先: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md` — 登録済みのツールとスキルを変えるときの確認
- `skills/plugins/ai-tools-knowledge/skills/codex-logs/SKILL.md` の `originator`、`copilot-logs/SKILL.md` の `client_name`
- Grep: `agent-compat/logs/agent-logs` — 導入コマンドを書いている所

## 触るファイル

### 変更

- knowledge: `skills/plugins/ai-tools-knowledge/skills/codex-logs/SKILL.md`・`copilot-logs/SKILL.md`
- registry: `registry/device-setup.yaml`・`registry/repo-tools.yaml`、使い方スキル `agent-logs-cli` の `requires_install`・`requires_env`
- registry の生成物: `docs/integrations/device-setup.md`（手で直さない）
- infra と同時: `workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/scope.toml` の `infra/agent-log-archive`、`maintenance/docs/repo-layout.md` の説明

## 決定事項・注意点／落とし穴

- **knowledge に書く事実**（2026-12-28、この Mac の実ログ）: codex の `originator` は `codex_vscode`・`codex-tui`・`codex_cli_rs`・`codex_exec`・`Codex Desktop`。codex の `source` は、VS Code でないものにも `vscode` と付く。Copilot の VS Code は `client_name` が `vscode-agent-host`（`sdk` は古い版の値として残した）。実行中に、`vscode-agent-host` の隣には `vscode.metadata.json` が無いこと、`client_name` が無いセッションや、`originator` が独自の値のセッションもあることが分かり、スキルに書いた。
- **registry**: `agent-log-archive` の項目は、`~/.config/agent-logs/config.toml` のキーと、`~/.local/state/agent-logs/push/<保管先>.json` の成功時刻を見る形に変える。検査は固定のパスを見るので、保管先の名前は全端末で `main` にする。見るツールに copilot を足す。`no_setup` にある `agent-logs` は `covers` へ移す（両方にあると検査が落ちる）。`AGENTFLOW_SESSION_TAGS` は、使い方スキルの `requires_env` と同じコミットで足す（片方だけだと検査が落ちる）。
- 導入コマンドに extra を付ける（`agent-logs[azure]`）。二重引用符の付け方は `agentflow-workflows` の項目に合わせる。
- **端末ごとに切り替える**。`registry` を先に変えると、切り替え前の端末は不足と表示される。これは正しい案内なので、そのまま使う。
- 手順 6 まで、古いスクリプトは動く。問題があれば、古いジョブに戻せる。

## ルール更新ポイント

- `maintenance/docs/repo-layout.md`: `infra/` と `agent-compat/` の担当の分け方（保管先を作るのは infra、送受信と形式は agent-logs）。

## 進め方

- **実行主体**: メインエージェント。各プランの `status` と `steps` を見て、条件を満たしたら次へ進む。ほかの端末の切り替えは、その端末でユーザーが接続文字列を入れてから行う。

## 報告事項

- [ ] 定期アップロードは 2026-12-24 から止まっている。移行が終わる前に古いセッションが端末から消えないよう、手で `just upload` を動かすかをユーザーに確認する（プラン作成時）

## 完了記録
