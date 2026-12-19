---
type: Plan Step
status: implementing-in-progress
---

# Step 6: 全端末への導入と通し確認

## やること

`mac`・`lenovo-windows`・`lenovo-wsl`・`gmktec-wsl` に CLI・スキル・フックを入れ、端末とリポジトリをまたいで依頼から返信までを通す。

1. サブモジュールとアンブレラの PR を `main` に入れ、各端末で取り込む。
2. Web UI で 4 端末を登録し、各端末でユーザーが `agent-mailbox init` を実行してトークンを入れる。
3. 各端末で CLI を入れ、`install-list.yaml` に足してから `skill-tools/apply.py --host <端末> --apply` でスキルとフックを入れる。Windows と WSL は続けて `SYNC --host <端末> --pull --name claude` で Claude の登録を正本へ取り込む。Codex は `/hooks` で信頼し直す。
4. 下の通し確認をする。

### 端末ごとにフックを入れるエージェント

| 端末             | 入れる                    | 入れない                                                             |
| ---------------- | ------------------------- | -------------------------------------------------------------------- |
| `mac`            | Claude・Codex・Kilo       | Antigravity（今の導入対象に無い）                                    |
| `lenovo-windows` | Claude・Antigravity・Kilo | Codex（今の導入対象に無い）                                          |
| `lenovo-wsl`     | Claude・Antigravity       | Codex（同上）、Kilo（WSL に入っていない）                            |
| `gmktec-wsl`     | Claude                    | Antigravity（WSL 側に入っていない）、Codex・Kilo（導入時に確かめる） |

Cursor と Copilot 用のフックは作らない。表に無い組み合わせは、ユーザーに頼まれたら足す。

### 通し確認

| 場面                                                            | 期待する結果                                                                     |
| --------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| Mac の AI から「`AI` リポジトリ・`lenovo-windows` 宛」に依頼    | Windows の次のセッションだけに出る。Mac と WSL には出ない                        |
| リポジトリだけを指定した依頼に、2 端末がほぼ同時に着手          | 1 端末だけが成功し、もう一方には着手者が出る。次のセッションでは出ない           |
| 宛先なしの依頼を Web UI から作成                                | どの端末のどのフォルダで起動しても出る                                           |
| ブランチを指定した依頼                                          | 同じ端末の 2 つの worktree のうち、そのブランチの側だけに出る                    |
| 同じ端末の worktree A から B へ依頼し、質問・返答・完了まで往復 | 相手側の worktree にだけ出て、書いた側には出ない                                 |
| アンブレラで着手し、`tools/` に移って `done`                    | 成功する                                                                         |
| `AI-tools` 宛の依頼                                             | アンブレラで起動したセッションにも、`tools/` で起動したセッションにも出る        |
| 受け手が質問 → 送り手が返答 → 受け手が完了報告                  | それぞれ相手の次のセッションに出て、`show` で読んだ後は出ない                    |
| 完了後に `reopen` で追加修正を依頼                              | 着手した端末＋リポジトリに届く                                                   |
| Web UI から送った依頼に、端末が着手して完了報告                 | Web UI の一覧に「未読」が付き、詳細を開いた後は消える                            |
| スマートフォンの Web UI から作成・編集・削除                    | すべて反映される                                                                 |
| 端末を 1 台失効                                                 | その端末だけが使えなくなり、起動時に 1 行で知らされる                            |
| ネットワークを切って起動                                        | 数秒以内にふつうに使える                                                         |
| `claude -p` と `agentflow` の実行                               | 何も差し込まれない（`claude -p`・`codex exec`・`kilo run` は Step 5 で確認済み） |

### 進み具合（2026-12-19）

- [x] PR とマージ — AI-agent-compat#10・AI-infra#7・AI-site#8・AI-tools#14・AI-workflow#12 とアンブレラ AI#16 で `main` に入れた。Windows・WSL での取り込みは導入時に行う
- [x] `mac` に導入 — CLI・スキル（Claude・Codex）・フック（Claude・Codex・Kilo）は導入済み。端末の登録・`init`・Codex の信頼も済み
- [ ] Windows・WSL に導入 — `mac` で数日使ってから。`install-list.yaml` にもまだ足していない
- [ ] 通し確認 — 未着手。登録済みは `mac` だけ

ユーザーが行うこと（`mac` は 2026-12-19 に完了。ほかの端末も同じ）:

1. Web UI の「端末」で `mac` を登録する（`infra/agent-mailbox` の `just device-register mac` でもよい）。
2. 自分の端末で `agent-mailbox init` を実行し、端末名・URL・トークンを入れる。
3. Codex の `/hooks` で信頼し直す（`agent_mailbox` を足し、`notify` も更新したため）。

## 読むべきファイル・実行推奨Grep

**導入の手順を確かめるため（優先度: 高）**

- 読む: `maintenance/docs/branch-and-pr-workflow.md` — サブモジュールを含む PR の順序
- 読む: `maintenance/docs/hook-distribution.md` の「グローバルインストール」
- 読む: `~/C/settings-multi-host/` の `hosts/<端末>/skill-tools/install-list.yaml`・`skill-tools/README.md`・`docs/hooks.md`・`docs/wsl.md` — 端末ごとの導入一覧

## 触るファイル

### 変更

- `~/C/settings-multi-host/hosts/{mac,lenovo-windows,lenovo-wsl,gmktec-wsl}/skill-tools/install-list.yaml`（別リポジトリ） — `agent-mailbox-cli` スキルと `agent_mailbox` フックを足す
- `~/C/settings-multi-host/hosts/{lenovo-windows,lenovo-wsl}/claude/settings.json`（別リポジトリ） — `--pull` で取り込む。手で編集しない
- `~/C/settings-multi-host/skill-tools/apply.py`（別リポジトリ） — skill-tools の新しいコマンド名に合わせる
- `infra/agent-mailbox/README.md`・`tools/agent-mailbox/README.md` — 実機で分かった手順と注意点

## 決定事項・注意点／落とし穴

| 決定                                                            | 理由                                                                         |
| --------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| 最初は `mac` だけに入れて数日使い、問題がなければ残りに広げる   | 全セッションの起動に影響するので、不具合の範囲を絞る                         |
| トークンの入力は必ずユーザーが自分の端末で行う                  | AI の会話とログに秘密を残さない                                              |
| 設定ファイル（トークン入り）は settings-multi-host で同期しない | 秘密をコミットせず、端末名の取り違えも防ぐ                                   |
| WSL は Windows と別の端末として登録する                         | settings-multi-host の端末の分け方に合わせる。ホームも作業フォルダも別にある |

注意点:

- Windows・WSL で取り込みを忘れると、次の同期でフックの登録が正本の内容に戻りうる。WSL の `claude` の同期は無効で、`~/.claude/settings.json` の `env` に秘密があるので、取り込んだ差分に秘密が無いことを確かめてからコミットする（`docs/wsl.md`）。
- `--global` の導入は `~/.claude/settings.json` を書き換えるので、競合したら Claude Code を閉じてやり直す。
- Windows のフックは `python`、macOS・WSL は `python3` で起動する。それぞれ 3.11 以上であることを先に確かめる（macOS の `/usr/bin/python3` は 3.9。そのときフックは「3.11 未満なので設定ファイルを読めません」と 1 行で知らせる）。
- Antigravity の `SessionStart` は実機で未確認（Step 5 は Mac に `agy` が無かった）。Windows・WSL で最初に、会話の開始時に 1 回だけ出ること、再開したときの動き、`injectSteps` の文面が AI に届くことを確かめる。
- Kilo の対話では、足した文面は画面に出ず AI にだけ届く（Step 5 で確認）。ユーザーは AI の最初の返答で知る。
- フックの通信・サーバーの失敗は、配置したフックの隣の `logs/agent_mailbox.log`（グローバルなら `~/.claude/hooks/logs/` など）に残る。届かないときはまずここと `agent-mailbox inbox` を見る。

## 実行中に判明した変更

- skill-tools 0.20.0 でコマンド名が変わり（`installed-skills` → `skills installed` など）、`settings-multi-host` の `skill-tools/apply.py` が動かなかったので直した。Windows・WSL では、先に `settings-multi-host` を取り込み、skill-tools も 0.20.0 以降にする。旧版の skill-tools では、直した `apply.py` は動かない。
- `settings-multi-host` の Mac の clone は origin/main と分岐している（端末 `gmktec-wsl` の追加などが未取り込み）。push の前に取り込む。`gmktec-wsl` も導入対象に足した（2026-12-19 にユーザーが決定）。

## ルール更新ポイント

- 実機で分かった制約は、`infra/agent-mailbox/AGENTS.md` か `hooks/AGENTS.md` の該当節に書く。新しいルールファイルは作らない

## 進め方

- **実行主体**: メインのエージェントとユーザー。Windows・WSL の操作は、その端末のセッションで行う。
- **TODO化**: 「PR とマージ」「mac に導入」「Windows・WSL に導入」「通し確認」の 4 項目。
