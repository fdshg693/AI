---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-index-order-and-size.md](01-index-order-and-size.md) — 索引の並び替えと、ファイルツリーの大きさの上限
- [x] [02-inherited-symbol.md](02-inherited-symbol.md) — `--symbol` で継承したメンバーを引く
- [x] [03-diff-class-members.md](03-diff-class-members.md) — `--diff` にクラスのメンバーの違いを出す
- [x] [04-skill-and-verification.md](04-skill-and-verification.md) — スキルの同期と実パッケージでの確認
- [ ] [05-enable-skill.md](05-enable-skill.md) — このリポジトリで使うスキルの対象に入れる

# pyinspect の索引・継承・クラスの差分の改善 - 概要

## 要件

- ファイルツリーが原因で索引が読みにくくならず、公開名がツリーより先に出る（公開名自体が多い配布物の大きさは対象外）。
- 継承したメソッドを、`--symbol` の引き直しなしで見つけられる。
- `--diff` で、ルート直下で公開されているクラスのメソッド・属性の追加・削除・変更が分かる。
- 上の 3 つが終わったら、スキル `inspecting-python-libraries` をこのリポジトリで実際に使える状態にする。
- 「解釈・要約はしない」「既定ではパッケージのコードを実行しない」は変えない。

### 現状の実測（2026-12-23、Windows）

| 観点                     | 結果                                                                                                                                              |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| 索引の大きさ             | openai 3.76.1 は 152,550 バイトで、143,137 バイトがファイルツリー。Public surface はその後ろ。次に大きい numpy は 46,676 バイト（ツリー 23,887）  |
| 深さで畳んだときの大きさ | openai のツリーは、`tree/openai/<dir>/<file>` の深さまで残すと 256 行・13,889 バイト                                                              |
| 継承                     | httpx 0.28.1 の `AsyncClient.build_request` は終了コード 6。定義は基底クラス `BaseClient` にある                                                  |
| クラスの差分             | httpx 0.27.0→0.28.1 で `Client.__init__` から `proxies` と `app` が消えたが、`--diff` に `Client` は出ない                                        |
| メンバーの差分の量       | クラス本体だけの比較で、httpx は変更 26。pydantic 2.9.0→2.14.4 は追加 40・削除 9・変更 41。sqlalchemy 2.0.30→2.1.10 は追加 159・削除 47・変更 197 |
| 比較の時間               | 上の 3 件は 0.2〜1.3 秒（起動を除く）                                                                                                             |
| テスト                   | 243 件、約 5 秒                                                                                                                                   |

## 実装ステップ

1. [01-index-order-and-size.md](01-index-order-and-size.md)
2. [02-inherited-symbol.md](02-inherited-symbol.md)
3. [03-diff-class-members.md](03-diff-class-members.md) — Step 2 の継承の解決を使う
4. [04-skill-and-verification.md](04-skill-and-verification.md) — Step 1〜3 が前提
5. [05-enable-skill.md](05-enable-skill.md) — Step 4 でコミットしたスキルを入れるので、必ず最後

## 主要な決定事項

| 決定                                                                                                       | 理由                                                                                                                |
| ---------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| 継承を `--diff` より先に作る                                                                               | 継承を見ないと、メソッドを基底クラスへ移しただけの変更が「削除」に見えるため                                        |
| フラグと終了コードは増やさない                                                                             | 3 つとも今の出力の不足なので、既定の動きを直す                                                                      |
| 継承で見つかったときは、`--symbol` の終了コードを 6 から 0 に変える                                        | 定義が見つかったため。見つからないときの 6 は変えない                                                               |
| 追うのは同じ配布物の中の基底クラスだけ。追えないことを注意書きにするのは、標準ライブラリと組み込み以外だけ | ほかの配布物は取得していない。`Protocol`・`Generic`・`Exception` などまで書くと、注意書きがほぼ常に出て役に立たない |
| 索引・差分のファイルは毎回作り直すので、キャッシュの移行はしない                                           | 古いキャッシュも次の実行で新しい形式になる                                                                          |

## 変更/新規ファイル一覧

### 変更

- `tools/pyinspect/pyinspect_core/` の `index.py`・`config.py`（Step 1）、`surface.py`（Step 2・3）、`diff.py`・`config.py`（Step 3・4）
- `tools/pyinspect/pyinspect_cli.py` — `--symbol`・`--diff` の `--help`（Step 2・3）
- `tools/pyinspect/tests/` の `test_index.py`（Step 1）、`test_symbol.py`（Step 2）、`test_diff.py`（Step 3・4）
- `tools/pyinspect/README.md` — 各ステップ
- `tools/_plugin/my-tools/skills/inspecting-python-libraries/SKILL.md`（Step 4）
- `skill-tools.example.yaml` と、端末ごとの `skill-tools.yaml`（Step 5）

新規ファイルは無い。

## ルール更新ポイント

- `tools/pyinspect/README.md`: CLI の契約の正本。契約を変えたステップの中で直す。
- `inspecting-python-libraries/SKILL.md`: 使い方の判断。Step 4 でまとめて直す（途中で直すと版が何度も上がるため）。
- リポジトリ全体の規約に足すものは無い。

## 進め方

- **実行主体**: メイン。Step 2・3 は同じファイルを続けて変えるので、並行させない。
- **TODO化**: 1 ステップを 1 TODO・1 コミットにする。Step 1〜4 は `tools` サブモジュールの `windows` ブランチでコミットし、アンブレラのポインタは Step 4 の最後に 1 回更新する。Step 5 はアンブレラでコミットする。
- **着手前**: `uv run plans/snapshot_plan.py plans/pyinspect-class-members` で初版を凍結する。
- **テスト**: 各ステップの最後に `tools/pyinspect` の全件を実行する。テストの通信は `FakeSession` で置き換える。
- **uv の版**: Git Bash の素の `uv` は古い版に解決されて `uv.lock` を読めないことがある。その場合は `mise exec -- uv` を使う。
