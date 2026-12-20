---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-index-entries.md](01-index-entries.md) — インデックスにフックとツールの行を足す（schema 3）
- [x] [02-search-cli.md](02-search-cli.md) — `index search` の横断検索と `--kind`
- [ ] [03-docs-and-consumers.md](03-docs-and-consumers.md) — 文書・コンパニオンスキル・`skill-search` エージェントの追随

# skill-tools の横断検索 実装プラン - 概要

`skill-tools index search` の対象を、スキルだけからスキル・フック・ツールに広げる。

## 要件

- 1 回の検索で、スキル・フック・CLI ツールをまとめて順位付けして返す。どの種類の結果かが分かる。
- `--kind skill|hook|tool` で種類を絞れる。`--kind skill` の順位とスコアは、今のスキル検索と変わらない。
- 結果から、そのまま `skills install`・`hooks install`・`tools install` に渡せる ID が得られる。
- 検索は local source と GitHub source の両方で動く。`tools install` は今までどおり local source だけで、GitHub source では clone が要る。
- フックやツールのカタログが読めなくても、スキルの検索は止めない。
- 埋め込み API に送るのは、今までどおり名前と説明（build 時）、検索語（search 時）だけ。

### 対象外

- ワークフローの検索。登録は 2 件だけで `workflows list` で足り、GitHub source にも対応していない。増えたら `kind` を足す。
- 配布しないフック（`distributable: false`。現在 3 件）。検索しても導入できない。`hooks list --all` で見る。
- skills-site の検索（別実装・別インデックス）。

## 現状（2026-12-20 に確認、skill-tools 0.21.0）

- インデックスの行は `SkillRecord` 専用で、137 件・約 7 MB。キーは `path`（`SKILL.md` の相対パス）。
- 足す対象は、配布するフック 14 件と登録ツール 24 件。ツールのうち `my-agents` と `agentflow` には、登録パスの直下に `README.md` が無い。
- 順位は、`name`・`description` の意味検索と本文の BM25 を RRF で統合したもの。

## 実装ステップ

| ステップ | 内容                                                                                      | 依存 |
| -------- | ----------------------------------------------------------------------------------------- | ---- |
| 01       | 3 種類を共通の行に変換し、schema 3 で書く。鮮度判定とベクトルの再利用も新しい行に合わせる | なし |
| 02       | 種類での絞り込み、結果の形、CLI の引数と出力、カタログとの照合                            | 01   |
| 03       | 利用者向けの文書と、検索結果を読むエージェントの更新                                      | 02   |

01 は 0.22.0、02 は 0.23.0 として別々にコミットする。01 だけの間にフックとツールが検索結果に混ざらないよう、01 では `index search` の対象をスキルの行に固定し、02 でその固定を `--kind` に置き換える。

## 主要な決定事項

| 決定                                                                                                                      | 理由                                                                                                                                                |
| ------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--kind` を省いたときは全種類を検索する                                                                                   | 「何で解決できるか」を種類を知らずに探せるようにするのが目的。スキルだけが要る呼び出し側は `--kind skill` を明示する（2026-12-20 にユーザーが了承） |
| フック・ツールのカタログが読めないときは、警告してその種類だけ飛ばす。スキルの不備は今までどおり終了コード 2              | 登録先は `tools`・`agent-compat`・`workflow` のサブモジュールにまたがり、一部が未初期化の clone では必ず読めない。今は動くスキル検索まで止めない    |
| インデックスは 1 ファイルのまま、行に `kind` を持たせる                                                                   | 設定（`index.path`）・鮮度判定・source の照合を 1 組で済ませられる                                                                                  |
| 行の一意キーは `(kind, canonicalId)`。`canonicalId` はスキルが `SKILL.md` の相対パス、フックがフック ID、ツールがツール名 | 各 `install` がそのまま受け取る値。名前は種類をまたいで重なりうる（例: `agent_mailbox` と `agent-mailbox` は別物だが紛らわしい）                    |
| 絞り込みは順位付けの前に行う                                                                                              | BM25 の統計と RRF の順位は検索対象の集合で決まる。後から間引くと `--kind skill` が今の結果と一致せず、`--top` の件数も足りなくなる                  |
| ツールの語彙検索には `README.md` を使う。無ければ説明文だけ                                                               | 一行の説明だけでは語が少なく当たりにくい。README は埋め込み API に送らない                                                                          |
| schema を 3 に上げ、旧インデックスは移行せず作り直す                                                                      | 今の schema 変更と同じ扱い。全件の埋め込み直しは 175 件程度で、移行コードを持つほどではない                                                         |

## 変更/新規ファイル一覧

パスは特記が無ければ `tools/skill-tools/` から。

| ファイル                                                                                                                                                                                                          | 変更                                       | ステップ |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ | -------- |
| `skill_tools/index/entries.py`                                                                                                                                                                                    | 新規。3 種類のカタログを共通の行に変換する | 01       |
| `skill_tools/models.py`                                                                                                                                                                                           | 共通の行の型、`SearchResult` の `kind`     | 01・02   |
| `skill_tools/index/build.py`・`embedding.py`                                                                                                                                                                      | 共通の行で build・検証・再利用             | 01       |
| `skill_tools/index/search.py`                                                                                                                                                                                     | 種類での絞り込み                           | 02       |
| `skill_tools/index/__init__.py`・`skill_tools/__init__.py`                                                                                                                                                        | 公開名の更新                               | 01・02   |
| `skill_tools/cli/index_cmd.py`                                                                                                                                                                                    | build の対象、`--kind`、出力               | 01・02   |
| `tests/test_index_search.py`・`test_cli_index.py`・`test_embedding.py` ほか                                                                                                                                       | テスト                                     | 01・02   |
| `pyproject.toml`・`CHANGELOG.md`・`docs/`・`README.md`                                                                                                                                                            | 版と文書                                   | 02・03   |
| `tools/_plugin/my-tools/skills/skill-tools-cli/`（リポジトリルートから）                                                                                                                                          | コンパニオンスキル                         | 03       |
| `maintenance/plugin/agents/skill-search.md`・`maintenance/docs/skill-tools-contract.md`・`maintenance/docs/repo-tools-config.md`・`docs/integrations/cli-tools.md`・`registry/repo-tools.yaml` のコメント（同上） | 利用側と規約                               | 03       |

## 実行中に判明した変更

- 01 と 02 を 1 コミットにする予定を、ユーザーの指示で 01 だけ先にコミットする形に変えた（「実装ステップ」と [02](02-search-cli.md) に反映）。

## ルール更新ポイント

- `tools/skill-tools/docs/index-and-search.md`: 検索対象・行の形・API に送る範囲の正本。01・02 の内容をここに書く。
- `maintenance/docs/skill-tools-contract.md`: ツールの `description` とフックの `description` が検索の入力になること、`README.md` が語彙検索に使われることを足す。
- 新しいルールファイルは作らない。

## 進め方

- **実行主体**: 01・02 は同じファイルを触るのでメインが続けて行う。03 もメインが行う。レビューだけサブエージェントに任せる。
- **TODO 化**: `tools/` の 01 のコミット（済）、02 のコミット（済）、文書のコミット、アンブレラのコミット（ポインタと 03 の残り）。
- 着手前に `uv run plans/snapshot_plan.py plans/skill-tools-cross-search` で初版を凍結する。
