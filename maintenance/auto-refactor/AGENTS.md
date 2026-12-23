# maintenance/auto-refactor

使い捨てのクローンで自動リファクタし、機械判定で採否を決める。使い方と検査の一覧は [README.md](README.md)、設計の理由は [プラン](../../plans/auto-refactor/00-overview.md)。

## どこに何があるか

- `scope.toml` — 対象外のパスと理由、判定に使うファイル、生成物の作り直し方、テストの起動方法
- `gate.toml` — 判定の基準。値の決め方はファイルのコメント
- `auto_refactor/workspace.py` — クローンの作成・巻き戻し・片付け、変更前のツリーへの一時的な入れ替え（`at_tree`）
- `auto_refactor/testing.py` — テストのグループの選択と実行、変更前の結果（揺れるテスト・実行した行）
- `auto_refactor/measure.py` — 静的解析の実行と前後の比較
- `auto_refactor/guard.py` — 関数の守りの強さ（わざと不具合を入れる）
- `auto_refactor/surface.py` — 外から見える形
- `auto_refactor/checks.py` — 差分だけを見る検査
- `auto_refactor/gate.py` — 検査を順に流す `Gate`
- `tests/test_samples.py` — 良い変更と悪い変更の見本

## 規則

- **判定の基準（`gate.toml`・検査）を変えるときは、`tests/test_samples.py` に見本も足す。** 悪い変更は、想定した検査で止まることまで確かめる。
- 調べられなかったものは合格にしない。ツールが動かない・結果が無いときは、例外か理由で不合格にする。
- 元のチェックアウトには書かない。Git・解析・テストは、`Workspace` の `root` の中のもの（クローンの venv とスクリプト）で動かす。起動側のものを使うと、元のチェックアウトを調べてしまう。
- 消す・戻す操作は `workspace.py` にだけ置き、目印（`workspace.json`）を確かめてから行う。
- 子プロセスは `proc.run()` で起動する。環境変数の掃除をここに集めている。
- `requires-python` は uv workspace 全体の範囲を決めるので、ほかのメンバーより狭くしない。
- `cognitive_threshold` は `maintenance/scripts/analysis/collectors/lizard.py` と同じ値にする（テストが確かめる）。
- `plans/` のプランが終わったら、`scope.toml` の `plan` 付きの対象外を消す。`create` が警告を出す。
- テストの無いパッケージにテストを足して起動方法が特殊なら、`scope.toml` の `groups` に書く。uv workspace のメンバーは自動で入る。
