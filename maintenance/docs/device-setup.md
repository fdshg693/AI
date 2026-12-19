---
type: Convention
title: 端末に必要な設定の一覧（device-setup.yaml）の書き方
description: Explains registry/device-setup.yaml, the SSOT for settings each device needs before this repository's skills, CLIs, hooks and infra work — item keys, check kinds, the required/optional rule, covers vs no_setup, and the check that stops undeclared additions. Use when adding an infra folder, a registered CLI, a distributable hook, a requires_env variable or a local config file, or when check_device_setup fails.
tags: [repo-wide, tools, hooks]
generated: { by: reference_agent/claude-opus-5-5, at: 2026-12-19T00:00:00Z }
status: stable
---

# 端末に必要な設定の一覧（device-setup.yaml）の書き方

[`registry/device-setup.yaml`](../../registry/device-setup.yaml) は、端末ごとに要る設定の正本。ここから利用者向けの [docs/integrations/device-setup.md](../../docs/integrations/device-setup.md) の表を生成し、`skill-tools doctor` が端末で不足を調べる（[doctor.md](../../tools/skill-tools/docs/doctor.md)）。

## いつ直すか

次を足す・消す・改名すると、`check_device_setup.py` が pre-commit と CI で不一致を止める。

| 対象                                        | 宣言の場所                             |
| ------------------------------------------- | -------------------------------------- |
| `infra/` のフォルダ                         | フォルダそのもの（追跡中のもの）       |
| 登録済みの CLI                              | `registry/repo-tools.yaml`             |
| 配布するフック                              | フックカタログの `distributable: true` |
| 登録済みスキルの `meta.requires_env` の変数 | `SKILL.md`                             |
| ローカル設定ファイル                        | `registry/local-configs.yaml`          |

端末側の設定が要るなら項目の `covers` に、要らないなら `no_setup` に理由つきで書く。両方には書けない。checkout していないサブモジュールの中は手元では調べず、CI に任せる。

別のサブモジュールに足したときは、そのサブモジュールのコミットの前に、アンブレラの `device-setup.yaml` を先に直しておく（検査は作業ツリーを読む）。

## 必須と任意

- **必須（`required`）**: 無いと、入れたものが**黙って働かない**。
- **任意（`optional`）**: 無くても、使うときのエラーや表示で気づける。

必須はすべての端末で必要とみなす。使わない端末が、端末側の設定で理由つきで外す。一覧の側に「どの端末で要るか」を端末名で書かない。

## 項目のキー

| キー      | 内容                                                                                                               |
| --------- | ------------------------------------------------------------------------------------------------------------------ |
| `id`      | 端末側の設定から参照する名前。**後から変えない**                                                                   |
| `title`   | 1 行の説明                                                                                                         |
| `why`     | 設定しないと何が起きるか                                                                                           |
| `level`   | `required`／`optional`                                                                                             |
| `scope`   | `device`（端末に 1 回）／`checkout`（clone ごと）                                                                  |
| `profile` | `owner` なら作者の基盤を使う端末だけの項目。省略時は誰にでも当てはまる                                             |
| `when`    | 要る条件（下記）。省略時は常に要る                                                                                 |
| `checks`  | 確かめ方。並べたものをすべて満たせば足りている                                                                     |
| `fix`     | 直すコマンドか操作。表示するだけで、実行はしない                                                                   |
| `by_user` | 秘密の入力・ログイン・画面での許可があり、AI に任せられない項目は `true`                                           |
| `doc`     | 手順の場所（リポジトリ相対。`#見出し` も可）。手順の本文はリンク先に置き、ここに写さない                           |
| `covers`  | この項目が受け持つもの。`infra`・`tools`・`hooks`・`env`・`local_configs` ごとの名前。同じ名前を複数の項目に書ける |

### `when`

`os`・`any`・`note` を書いたものは、すべて満たすときに要る。

- `os` — `windows`・`macos`・`linux`（WSL を含む）のどれか。
- `any` — `command`（PATH にある）・`skill`・`hook`（`--global` で入れた）のどれか 1 つ。`hook: "*"` は 1 つでも入れたとき。`agent` で入れた先を絞れる。
- `note` — 機械では判定できない条件の文。任意の項目でだけ使える。

## チェックの種類

任意のコマンドは書けない。source は GitHub にもできるので、取得したファイルの内容を端末で実行させないため。

| 種類           | 見るもの                                                                               |
| -------------- | -------------------------------------------------------------------------------------- |
| `env`          | 環境変数が空でない（Claude Code の `settings.json` の `env` も見る）                   |
| `file`         | ファイルかフォルダがある                                                               |
| `config_key`   | TOML・JSON・YAML・`.env` のキーが空でない。入れ子は `.` でつなぐ                       |
| `config_match` | 秘密でない値が期待どおり                                                               |
| `command`      | PATH にある。`min_version` で最低の版。`name` は OS ごとに分けられる                   |
| `recent`       | JSON に記録された時刻が `within_days` 日以内。`mode` は `all` か `any`。無いキーは不足 |
| `claude_env`   | Claude Code の `env`。管理者設定と `~/.claude/settings.json` を合わせて見る            |
| `codex_trust`  | Codex に入れた各フックに、信頼の記録がある                                             |
| `manual`       | 自動では確かめられない。確かめ方の文                                                   |
| `any_of`       | どれか 1 つを満たす。組で満たす必要があるものは、中に `all_of` を書く                  |

- `any_of` の中の環境変数が空文字で設定されているときは、それに当たる設定ファイルのキー（`TAVILY_API_KEY` と `api_key` のように、変数名の末尾と一致するもの）があっても不足になる。
- 期待値は `{ equals: 文字列 }` か `{ url: { scheme, port, path } }`。送信先は形だけを書く。
- パスは `~/` で始まるか、リポジトリ相対。OS ごとの絶対パスが要るもの（管理者設定など）は、チェックの実装が持つ。
- IP アドレス・URL・アカウント名・秘密は書かない（公開リポジトリ）。IP アドレスと URL は検査でも止める。
- 種類を増やすときは、`maintenance/scripts/plugin_meta/util/device_setup_config.py` の検証とこの表、`tools/skill-tools/skill_tools/device_setup/checks.py` を一緒に直す。**読める skill-tools を先に各端末へ配り、yaml で使うのはその後にする。** 古い skill-tools は知らない種類を `unknown` とし、必須の項目なら `doctor --exit-code` が失敗する。

## 検査と生成

| 役割                 | スクリプト                                                              | 手で動かす                                                        |
| -------------------- | ----------------------------------------------------------------------- | ----------------------------------------------------------------- |
| 形式と書き漏れの検査 | `maintenance/scripts/check/check_device_setup.py`                       | `just --justfile maintenance/scripts/justfile device-setup-check` |
| 利用者向けの表の生成 | `maintenance/scripts/plugin_meta/generate/generate_device_setup_doc.py` | `just --justfile maintenance/scripts/justfile device-setup-doc`   |

表に出すのは「項目・要る端末・無いとどうなるか・直し方・手順」だけ。チェックの細部は出さない。

## 関連

- [repo-ssot-pattern](./repo-ssot-pattern.md) — SSOT と生成の共通の形
- [repo-layout](./repo-layout.md#ローカル設定ファイル) — ローカル設定ファイルと example
- [hook-distribution](./hook-distribution.md) — 配布するフック
