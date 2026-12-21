---
type: Plan Step
status: implementing-done
---

# Step 1: copy 方式のスキルを local source へ書き戻す `skills upstream`

## やること

`skill-tools skills upstream [skills ...] [--project-dir DIR | --global] [--all] [--dry-run] [--force] [--include-new] [--include-deleted]` を足す。copy 方式の manifest entry ごとに、配置先・source・base（manifest の記録ハッシュ）を比べて、配置先で変わったファイルを source のスキルディレクトリへ書き、書き戻したファイルの manifest のハッシュだけを付け直す。

記号: L = 配置先のファイル、S = source のディスク上のファイル（今の `bundle.files` 経由ではなく、catalog で引いたスキルディレクトリ + 相対パスを直接読む）、B = manifest の `files` の記録ハッシュ（install は `source.read_file()` のバイト列をそのまま書くので、インストール時の S と一致する）。

ファイルごとの判定:

| 状態                                               | 扱い                                                                                                                                                                                      | manifest                    |
| -------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------- |
| L = B                                              | 何もしない（S だけが変わっていても触らない。次の `skills update` が取り込む）                                                                                                             | B のまま                    |
| L ≠ B かつ S = B                                   | 書き戻す（L を S へ）                                                                                                                                                                     | L のハッシュにする          |
| L ≠ B かつ S = L                                   | 書かない（既に同じ）                                                                                                                                                                      | L のハッシュにする          |
| L ≠ B かつ S ≠ B かつ S ≠ L                        | 衝突。`--force` が無ければ全体を止める                                                                                                                                                    | —                           |
| L ≠ B かつ S が無い（source で消された・移された） | 衝突（`--force` で作り直す）                                                                                                                                                              | `--force` 時は L            |
| L が消えた                                         | 既定では書き戻さず `skip: deleted` と出す。`--include-deleted` かつ S = B なら source から削除、S ≠ B なら衝突                                                                            | 削除時はその記録を外す      |
| manifest に無い新規ファイル                        | `--include-new` のときだけ追加。バンドルポリシーで除外されるもの・`.skill-tools` の `include:` で復帰する gitignore 済みのもの（`.env` など）は追加しない。S に同名があり内容が違えば衝突 | 追加時は L のハッシュを足す |

- 配置先のディレクトリごと無い entry（`installation_missing`）は対象外で、終了コード 4。source のスキルを丸ごと消す操作にはしない。
- B にあるが gitignore 済みで `include:` から入ったファイル（`.env` など）は、L ≠ B でも既定では書き戻さず `skip: ignored` と出す（配置先固有の値に書き換えられていることが多いため）。

## 読むべきファイル・実行推奨Grep

**既存の drift 判定と manifest を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/install/manifest_verify.py` — `copy_entry_drift`・`unmanaged_paths`・`installation_missing`・`resolve_install_path`
- 読む: `tools/skill-tools/skill_tools/install/manifest_entries.py` — `make_entry`・`normalized_source`（manifest の `source.path` がプロジェクト相対になる場合がある）
- 読む: `tools/skill-tools/skill_tools/install/installer.py` — install がファイルをどう書くか（B = インストール時の S の前提の裏付け）
- 読む: `tools/skill-tools/skill_tools/cli/skills_update.py` — `_unchanged` と `verify_entry` の組み合わせ。manifest の付け直し方が次の update を止めないことを確かめる
- 読む: `tools/skill-tools/skill_tools/cli/skills_adopt.py` — manifest だけを書く既存コマンド。対象の選び方（パス／スキル名／`--all`）、`--target`、`--global`、終了コードの手本

**source 側の解決と書き込みの安全性を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/source/__init__.py` — `LocalSource._resolve`（root 外・リンク経由の検査）、`_git_ls_files`（`--cached --others --exclude-standard`）、`discover_catalog`（canonicalId → スキルディレクトリ）
- 読む: `tools/skill-tools/skill_tools/install/policy.py` — 新規ファイルに当てるバンドルポリシーと `include:`
- 読む: `tools/skill-tools/skill_tools/install/state.py` — `_project_install_lock`
- 読む: `tools/skill-tools/docs/safety.md` — 終了コードの割り当て（`2` 設定・catalog、`3` source、`4` install・drift）

**記録・CLI の接続箇所を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/cli/skills_cmd.py` — サブコマンドの登録（`_add_adopt_command` と同じ形で足す）
- 読む: `tools/skill-tools/skill_tools/projects/events.py`・`tools/skill-tools/skill_tools/projects/report.py`（`COUNTED_OPERATIONS`）・`tools/skill-tools/skill_tools/cli/recording.py`・`tools/skill-tools/skill_tools/telemetry/records.py` — 操作の記録
- 読む: `tools/skill-tools/tests/test_adopt.py` — テストの組み立て方（一時 source・一時プロジェクト）
- 読む: `tools/skill-tools/AGENTS.md` — 版と CHANGELOG の規約（挙動を変えるコミットで上げる）

## 触るファイル

- 新規: `tools/skill-tools/skill_tools/install/upstream.py` — 3 者比較の計画（ファイルごとの判定。base の取り方は差し替えられる形にして Step 2 の link entry に備える）、source への書き込みと退避・復元、manifest の付け直し
- 新規: `tools/skill-tools/skill_tools/cli/skills_upstream.py` — 引数の解釈、対象 entry の選択、計画の表示（`--dry-run`）、終了コード、書いたファイルの属する git リポジトリの表示と案内
- 変更: `tools/skill-tools/skill_tools/cli/skills_cmd.py` — `upstream` の登録と `--help`（例を含む）
- 変更: `tools/skill-tools/skill_tools/projects/events.py`（必要に応じて `report.py`・telemetry） — 操作 `upstream` の記録（下の注意点の互換性を満たす形で）
- 変更: `tools/skill-tools/pyproject.toml`・`tools/skill-tools/CHANGELOG.md` — 挙動を変えるコミットで版（マイナー）と見出しを足す
- 新規: `tools/skill-tools/tests/test_upstream.py` — 判定表の各行、衝突で何も書かないこと、`--force`、`--include-new` とポリシー除外、`--include-deleted`、ディレクトリごと無い entry、`--global`、source 不一致・catalog に無いスキルの終了コード、書き戻し後に S だけ変わったファイルがある状態でも `skills update` が drift で止まらず取り込むこと

## 決定事項

| 決定                                                                                                                                                                                                                                                                                     | 理由                                                                                                                                                     |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 書く前にすべての対象 entry の計画を作り、1 つでも衝突があれば何も書かない（終了コード 4、衝突したファイルを列挙）                                                                                                                                                                        | `skills adopt` と同じ「全部か無しか」。部分的な書き戻しは source を中途半端な状態にする                                                                  |
| manifest の付け直しは、書き戻した／既に同じだったファイルだけを L のハッシュにする。他は B のまま、`version` も変えない                                                                                                                                                                  | source 全体のハッシュで付け直すと、S だけ変わったファイルが modified、source で足されたファイルが missing の drift になり、次の update が止まる          |
| source への書き込みは journal を使わない。書く前に対象ファイルを一時ディレクトリ（`.skill-tools` 以外。OS の一時領域）へ退避し、ファイルごとに一時ファイル→置き換え。途中で失敗したら退避から戻して終了コード 4。書く直前にもう一度 S のハッシュを確かめ、計画時から変わっていれば止める | `transaction.py` は install root と state_dir が前提で、source の clone には置けない。計画と書き込みの間に別のエージェントが source を変える競合も狭める |
| 書き込み先は `LocalSource._resolve` 相当で検査し、source root の外・リンク（Junction・symlink）経由のパスには書かない                                                                                                                                                                    | アンブレラは `.links.yaml` で Junction を作る。リンクを辿って別の場所を書き換えない                                                                      |
| canonicalId は今の catalog で引く。catalog に無い（移動・改名された）スキルは終了コード 2 で止める                                                                                                                                                                                       | 古いパスに書くと、どこからも参照されないファイルができる                                                                                                 |
| 書き戻し先は、manifest の `source` が local で、今の設定の source と同じ clone のときだけ。違う・GitHub source のときは終了コード 3（source）で止め、Step 2 の `--patch` を案内する                                                                                                      | `docs/safety.md` で `3` は source の問題                                                                                                                 |
| 出力の最後に、書いたファイルが属する git リポジトリのルート（`git -C <dir> rev-parse --show-toplevel`）ごとに件数を出し、「版を上げて、そのリポジトリでコミットする」と案内する。git が無ければ案内だけ省く                                                                              | AI リポジトリではスキルがサブモジュールの中にあり、コミット先を間違えやすい                                                                              |
| 対象のスキルに open のフィードバックがあれば、件数と `feedback list <name>` を案内する                                                                                                                                                                                                   | 書き戻しで直した FB を `feedback resolve` で閉じる流れにつなぐ                                                                                           |

## 注意点・落とし穴

- manifest の `source.path` はプロジェクト相対で記録されることがある（`normalized_source`）。比較の前に絶対パスへ戻し、今の設定の source と `resolve()` 同士で比べる。
- source のファイル一覧は `git ls-files --cached --others --exclude-standard` なので、ignore されていない新規ファイルは add しなくても配布対象になる。`.gitignore` に当たるものは配布されない（案内もこの通りに書く）。
- events の記録は利用者ごとに 1 つの共有ファイル。`OPERATIONS` に `upstream` を足すと、同じ端末の古い skill-tools の厳格な `read_events` が例外を出し、`projects` 系が止まる恐れがある。実装前に古い版が未知の operation をどう扱うかを確かめ、壊れるなら `upstream` は events に書かない（run log だけ）か、既存 operation のまま detail で区別する。`report.py` の集計と telemetry 側の受け付けも同時に確認する。
- 配置先のファイルが symlink・Junction のものは書き戻さない（`is_link_like`。既存の検査と同じエラー）。
- Windows では改行コードの違いだけで L ≠ B になりうる。install はバイト列のままコピーしているので、比較もバイト列で行い、正規化しない。
- 書き戻しの後、同じスキルを copy で入れた他のプロジェクトは次の `skills update` で取り込む。そのプロジェクト側にも編集があれば、そこでは drift で止まる（既存の挙動。Step 6 の docs に書く）。

## ルール更新ポイント

- このステップでは無し（文書・スキルへの反映は Step 6 にまとめる。CHANGELOG はこのステップのコミットに含める）。

## 進め方

- **実行主体**: メインエージェント。判定表のテストを先に書いてから `upstream.py` を実装する。
- **TODO化**: 「events 互換性の確認」「計画（判定）とテスト」「書き込み・退避と manifest の付け直し」「CLI と記録（版・CHANGELOG を含む）」の 4 項目。挙動が外から見える変更は最後の 1 コミットにまとめ、そこで版と CHANGELOG を上げる。

## 実行中に判明した変更

- events には `upstream` を書かない（run log だけ）。古い skill-tools の `read_events` は未知の operation で例外を出し `projects` 系が止まるため（注意点の分岐どおり）。`events.py`・`report.py`・telemetry は変更なし。詳細は [progress/01-implementation-notes.md](progress/01-implementation-notes.md)
- link 方式の entry は、名前で指定すると終了コード 4、`--all` では `skip:` で飛ばす（Step 2 で書き戻しに置き換える）。配置先が無い entry・source の違う entry も `--all` では飛ばし、名前で指定したときだけ止まる
- 対象の指定は `skills adopt` と同じく「スキル名か `--all` のどちらか一方」（どちらも無い・両方は終了コード 2）
