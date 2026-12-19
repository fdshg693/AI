---
type: Plan
status: implementing-in-progress
order: 2/2
depends_on:
  - ../agent-mailbox/00-overview.md # Step 5 の着手までに、Step 6 の mac の端末登録と init が済んでいること。Step 1〜4 は先に進めてよい
---

## 実装ステータス

- [x] [01-research-setup-inventory.md](01-research-setup-inventory.md) — 必要な設定の棚卸しと、必須・任意の分類
- [x] [02-registry-and-doc.md](02-registry-and-doc.md) — 一覧の正本 `registry/device-setup.yaml`、生成する文書、書き漏れの検査
- [x] [03-infra-client-setup.md](03-infra-client-setup.md) — infra の端末側の手順の穴を埋める（ai-logs の macOS 対応など）
- [ ] [04-skill-tools-doctor.md](04-skill-tools-doctor.md) — `skill-tools doctor` と、導入時の警告
- [ ] [05-handoff.md](05-handoff.md) — `mac` での確認と、settings-multi-host への引き渡し

# 端末に必要な設定の文書化と doctor 実装プラン - 概要

このリポジトリのスキル・ツール・フック・infra を端末で実際に働かせるための設定を 1 か所に宣言し、文書と `skill-tools doctor` で不足を見つけられるようにする。

## 要件

- settings-multi-host の作業者（人間・AI）に「`docs/integrations/device-setup.md` を見て、各端末で `skill-tools doctor` が通る状態にして」と言えば済むようにする。
- スキル・ツール・フックの動作条件（環境変数・設定ファイル・前提 CLI）の不足を、導入時の警告と導入後のチェックで知らせる。
- infra は、デプロイとは別に**端末ごとに要る設定**を文書化する（ai-logs の送信設定、agent-log-archive の接続文字列と定期実行、agent-mailbox の端末登録）。
- このリポジトリに設定の要るものを足したとき、一覧への書き漏れを pre-commit と CI で止める。足した項目は、settings-multi-host を直さなくても各端末の doctor に不足として出る。
- doctor は読み取り専用。秘密の値は表示しない。

## 背景（2026-12-19 に確かめたこと）

`mac` では `skill-tools status --global` が 13 件すべて `up-to-date` なのに、次は何も動いていない。**ファイルが最新かどうかと、働いているかどうかは別**で、今は後者を見る手段が無い。

| 対象              | 今の状態                                                                                                                                                                                  |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ai-logs           | `mac` の `~/.claude/settings.json` に送信設定が無い。`just env-install` は Windows と WSL 用で、`mac` で既定のまま動かすと、自端末へ書き込んだ後に `wsl.exe` が無くてエラーで終わる       |
| ai-logs（同期）   | `lenovo-windows`・`gmktec-wsl` は `settings.json` をファイルごと同期していて、正本に `env` が無い。`SYNC` で送信設定が消え、逆に `--pull` するとトークンが git 管理下のファイルに入りうる |
| ai-logs（古い値） | settings-multi-host の `lenovo-windows/env.yaml` に、廃止した gRPC・平文 `4317` の定義が無効のまま残っている。有効にしても届かない                                                        |
| agent-log-archive | `mac` に `.env`・`timer.yaml`・実行記録が無い。Claude Code は既定 30 日で古いセッションを消すので、その前のログは戻らない                                                                 |
| agent-mailbox     | `mac` にフックは入っているが端末設定が無い。未設定のフックは何もしないので、気づけない                                                                                                    |
| スキルの環境変数  | `meta.requires_env` は導入時に見ていない。必須と任意が混ざり、`python` など環境変数でない値もある                                                                                         |
| フックの前提      | `hooks install` は `requires_tools` が PATH に無いときだけ警告する。設定ファイルは見ない                                                                                                  |

## 全体像

```text
registry/device-setup.yaml（正本・手編集）
  ├─▶ docs/integrations/device-setup.md   人と AI が読む一覧（表は生成）
  ├─▶ skill-tools doctor                  端末で不足を調べる（読み取り専用）
  ├─▶ skills / hooks / tools install      入れたものに関係する不足を警告する
  └─▶ check_device_setup.py               書き漏れを pre-commit・CI で止める

settings-multi-host（別リポジトリ）
  hosts/<端末>/skill-tools/skill-tools.yaml の doctor   profile と、使わない項目の理由（skip）
  skill-tools/apply.py の最後に skill-tools doctor           不足があれば失敗扱い
```

### 責任の分け方

| AI リポジトリ                           | settings-multi-host                      |
| --------------------------------------- | ---------------------------------------- |
| 何が必要か、なぜ要るか、どう確かめるか  | どの端末で使わないか（理由つき）         |
| 設定を入れる手順とコマンド（各 README） | 値の配り方（`make env`・`SYNC`・手入力） |
| doctor の実装                           | doctor を実行し、不足を残さない運用      |

## 実装ステップ

1. [01-research-setup-inventory.md](01-research-setup-inventory.md) — 候補を洗い出し、必須・任意と確かめ方を決める。`settings.json` の同期とトークンの衝突の避け方も決める。
2. [02-registry-and-doc.md](02-registry-and-doc.md) — 正本の yaml、文書の生成、書き漏れの検査。文書だけで読める形はここでそろう。
3. [03-infra-client-setup.md](03-infra-client-setup.md) — 一覧から指す先の手順を、全端末で実行できる状態にする。管理者設定への書き込みと Codex の設定もここ。
4. [04-skill-tools-doctor.md](04-skill-tools-doctor.md) — 正本を読むチェックと警告。
5. [05-handoff.md](05-handoff.md) — **引き渡せるのはここから。**`mac` で不足ゼロまで通し、settings-multi-host の作業者へ依頼文を渡す。

Step 3 と Step 4 は互いに依存しないので並行できる。

## 主要な決定事項

| 決定                                                                                                                       | 理由                                                                                                                                                          |
| -------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 正本は新しいファイル `registry/device-setup.yaml`                                                                          | `repo-tools.yaml` とフックの `catalog.json` は未知のキーをエラーにするので、キーを足すと古い skill-tools が動かなくなる。infra の項目はどちらにも置き場が無い |
| 作者の基盤（ai-logs・agent-log-archive・agent-mailbox）の項目は、端末の設定に `doctor.profile: owner` がある場合だけ調べる | このリポジトリは公開なので、第三者の端末に作者の基盤を必須と出さない。調べなかったことは件数で表示する                                                        |
| チェックは `skill-tools doctor` に置き、新しい CLI を作らない                                                              | 全端末に入っていて、`registry/` の読み取り・グローバルの導入記録・終了コードの規約がそろっている。複数グループにまたがる操作は単独の動詞にする規則にも合う    |
| 必須の項目は全端末で必要とみなし、使わない端末だけが理由つきで `skip` する                                                 | 端末側に「要るもの」を書かせると、新しい項目の追加漏れに気づけない                                                                                            |
| yaml には決まった種類のチェックだけを書き、任意のコマンドは書けなくする                                                    | source は GitHub にもできる。取得したファイルのコマンドを端末で実行させない                                                                                   |
| doctor は直さない。直し方のコマンドと文書の場所を出す                                                                      | 秘密の入力・費用・実環境への書き込みを含み、settings-multi-host も利用者が頼んだときだけ反映する規則を持つ                                                    |
| 手順の本文は各 README に残し、一覧からはリンクする                                                                         | 同じ手順を 2 か所に書くと、仕様変更でずれる                                                                                                                   |
| 定期実行は「登録したか」ではなく「最近成功したか」で見る                                                                   | 登録だけ残って失敗し続ける状態を見つけられる                                                                                                                  |
| 無いと黙って働かないものを必須、エラーや表示で気づけるものを任意とする                                                     | 気づけない不足だけを失敗扱いにし、任意の機能で doctor が落ち続けるのを防ぐ（Step 1 で決定）                                                                   |
| ai-logs の送信設定は、`settings.json` を同期する端末だけ Claude Code の管理者設定に置く                                    | 同期で消えず、トークンが git に入らない。同期しない端末に管理者権限を求めない（Step 1 で決定）                                                                |
| Codex の送信設定も、Codex を使う端末では必須にする                                                                         | 実際に使っている端末がある（Step 1 でユーザーが決定）                                                                                                         |

## 変更/新規ファイル一覧

### 新規

- `registry/device-setup.yaml`
- `docs/integrations/device-setup.md`
- `maintenance/scripts/check/check_device_setup.py`、`maintenance/scripts/plugin_meta/generate/generate_device_setup_doc.py` とそれぞれのテスト
- `maintenance/docs/device-setup.md`
- `tools/skill-tools/skill_tools/device_setup/`、`tools/skill-tools/skill_tools/cli/doctor_cmd.py`、`tools/skill-tools/docs/doctor.md` とテスト

### 変更

- `infra/ai-logs/`（`scripts/client_env.py`・`scripts/verify_client.sh`・`justfile`・`docs/client-setup.md`・`README.md`）、`infra/agent-log-archive/README.md`
- `tools/skill-tools/`（設定の読み込み、`skills`・`hooks`・`tools` の導入コマンド、docs、CHANGELOG）
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`、`requires_env` が不正確なスキル
- `maintenance/scripts/precommit/__main__.py`、`maintenance/scripts/justfile`、`.github/workflows/umbrella-check.yml`
- `docs/integrations/index.md`、`README.md`、`AGENTS.md`、`infra/AGENTS.md`、`workflow/AGENTS.md`、`mcps/AGENTS.md`

`~/C/settings-multi-host` はこのプランでは変更しない。変更内容は Step 5 の依頼文で渡す。

## ルール更新ポイント

- `AGENTS.md`・`README.md` — SSOT yaml の一覧に `device-setup` を足し、「端末側の設定が要るものを足したら `registry/device-setup.yaml` に書く」を 1 行足す（Step 2）
- `maintenance/docs/device-setup.md` — 項目の書き方、必須・任意の基準（Step 2）
- `maintenance/docs/repo-ssot-pattern.md`・`skill-tools-contract.md` — 新しい SSOT と入力契約（Step 2・4）
- `infra/AGENTS.md` — README に「端末側の設定」節を置く規則（Step 3）。`workflow/AGENTS.md`・`mcps/AGENTS.md` には、設定を足したら一覧も直す旨を 1 行（Step 2）

## 進め方

- **実行主体**: メインのエージェント。Step 3（`infra/`）と Step 4（`tools/`）は別のサブモジュールなので、並行するなら 1 つずつサブエージェントに任せてよい。
- **TODO化**: ステップごとに 1 コミット以上。サブモジュールの変更は、中でコミットしてからアンブレラのポインタを更新する。
- トークンの入力・端末の登録・定期実行の登録はユーザーが行う。
