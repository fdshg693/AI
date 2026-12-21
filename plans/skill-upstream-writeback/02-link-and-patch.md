---
type: Plan Step
status: implementing-done
---

# Step 2: link 方式の書き戻しと `--patch`

## やること

- link 方式の entry（配置先はストアを指すリンク）を `skills upstream` の対象にする。編集はストアのコピーに入っている。ストアは自身を install root とする manifest（`<store>/.skill-tools/manifest.json`、`files` のハッシュ付きの copy entry）を持つので、その記録を B にして Step 1 と同じ判定で source へ書き戻し、ストアの記録を付け直す。プロジェクト側の entry（`files: {}` と `store` だけ）は書き換えない。
- `--patch [FILE]` を足す。source にも manifest にも書かず、配置先と元の中身との unified diff を標準出力かファイルへ出す。GitHub source・別の clone を指す entry・衝突したときの受け渡し用（AI リポジトリ側で `git apply` するか、`feedback add` の本文に貼る）。

## 読むべきファイル・実行推奨Grep

**ストアの記録と drift を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/docs/link-mode-and-store.md` — ストアの構造、「リンクしたスキルを編集するとストアの drift になり update が止まる」挙動
- 読む: `tools/skill-tools/skill_tools/install/store.py`（冒頭のロック順の不変条件）・`tools/skill-tools/skill_tools/install/store_links.py` — ストアの manifest・`referrers.json`・drift 検査
- 読む: `tools/skill-tools/skill_tools/install/manifest_verify.py` — `verify_link_entry`・`link_store_root`

**差分の元の中身の取り方を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/source/__init__.py` — `GitHubSource` が commit SHA を ref に取れること、manifest の `source` に記録される commit
- Grep: `difflib` in `tools/skill-tools/` — 既存の差分表示があれば合わせる。無ければ `difflib.unified_diff` で、パスは source ルート相対（`git apply` がそのまま使える形）にする

## 触るファイル

- 変更: `tools/skill-tools/skill_tools/install/upstream.py` — link entry の B をストアの manifest から取る分岐、`--patch` の生成
- 変更: `tools/skill-tools/skill_tools/install/store.py` — 書き戻し後にストア entry の記録ハッシュを付け直す関数（ストアのロックの中で）
- 変更: `tools/skill-tools/skill_tools/cli/skills_upstream.py` — `--patch` の引数と、GitHub source のときの案内（終了コード 3 の代わりに `--patch` を勧める）
- 変更: `tools/skill-tools/pyproject.toml`・`tools/skill-tools/CHANGELOG.md` — 挙動を変えるコミットで版と見出し
- 変更: `tools/skill-tools/tests/test_upstream.py` — link entry の書き戻し、ストアの付け直し後に `store update`／`skills update` が止まらないこと、`--patch` の出力が `git apply --check` を通ること、元の中身が得られないファイル・バイナリが patch から外れて警告されること

## 決定事項

| 決定                                                                                                                                                                                                                  | 理由                                                                                                                     |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| link entry の書き戻しではストアのロックだけを取る（プロジェクトのロックは取らない）                                                                                                                                   | `store.py` の不変条件は「ストアとプロジェクトのロックを同時に持たない」。プロジェクト側の entry は変わらないので要らない |
| ストアの記録を付け直すと、同じストアを指す他のプロジェクトも「最新」になる                                                                                                                                            | ストアの中身＝書き戻した source なので正しい。他のプロジェクトへの影響は、リンクなので書き戻しの前から出ている           |
| `--patch` の差分の元: GitHub source は manifest に記録した commit から取り直した中身。local source は S = B のファイルだけ S を使い、S ≠ B のファイルは元の中身が得られないので外して `skip: base unavailable` と出す | B はハッシュしか持たない。S ≠ B のときに S を元にすると、source 側の変更を巻き戻す patch になる                          |
| `--patch` は書き込みと併用しない（`--patch` を付けたら何も書かない）                                                                                                                                                  | 「差分を見るだけ」と「反映する」を 1 回の実行で混ぜない                                                                  |
| バイナリ（UTF-8 で読めない）ファイルは patch に入れず、`skip: binary` と出す                                                                                                                                          | `git apply` 用の binary patch を作る実装は割に合わない                                                                   |

## 注意点・落とし穴

- Windows ではリンク経由でストアのファイルを開いているプロセスがあると置き換えに失敗する（docs の既知の制約）。ストアの付け直しが失敗したら終了コード 4 とし、source 側に書いた分を退避から戻す。
- manifest に commit が記録されていない（古い版で入れた）GitHub entry は、`--patch` の元が得られない。そのファイルは外して警告する。

## ルール更新ポイント

- このステップでは無し（Step 6。CHANGELOG はこのステップのコミットに含める）。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 「link entry の書き戻し」「`--patch`」の 2 項目。それぞれ挙動を変えるので、各コミットで版と CHANGELOG を上げる。

## 実行中に判明した変更

- Step 1 の時点で、link 方式の entry は `skills_upstream.py` の `_targets` が拒否している（名前指定は終了コード 4、`--all` は `skip:`）。ここで書き戻しに置き換える。B は `plan_entry` の引数 `base_hashes`、配置先のディレクトリは `install_dir` で差し替えられる
- GitHub source は `_command_upstream` の先頭で `SourceError`（終了コード 3）にしている。`--patch` の案内はここに足す
- 計画と書き込みを、コピーの entry はプロジェクトのロック、link の entry はストアごとのロックで別々に行う。まず全部を計画して衝突があれば何も書かず、書くときはロックを取り直して計画し直し、最初の計画と同じときだけ書く（[02 の実装メモ](progress/02-implementation-notes.md)）
- manifest の検証が GitHub の entry に `commit` を必須にしているので、「commit の記録が無い GitHub entry」は起こらない。代わりに local の clone が消えた entry を `base unavailable` として外す
- `--patch` は設定中の source を使わず、entry ごとに記録した source（local の clone、GitHub は記録した commit）から元の中身を取る。版は link の書き戻しが 0.25.0、`--patch` が 0.26.0
