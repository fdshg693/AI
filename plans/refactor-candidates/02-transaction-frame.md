---
type: Plan Step
status: implementing-done
---

# Step 2: skill-tools のトランザクションの枠を 1 つにする

## やること

`tools/skill-tools/skill_tools/install/` の 4 関数が、確定と復旧の同じ手順を自前で書いている。これを `transaction.py` の 1 つのコンテキストマネージャにまとめる。

- `installer.py` の `_execute_install_locked`（コピーの設置）と `execute_remove_locked`（削除）
- `link_install.py` の `execute_link_install_locked`（リンクの設置）
- `transaction.py` の `execute_file_transaction`（フックのファイル）

| 枠が持つもの                                                        | 呼び出し側に残すもの                                     |
| ------------------------------------------------------------------- | -------------------------------------------------------- |
| 変更前の manifest を読み、ジャーナルを作って書く                    | 操作の一覧の組み立て、ジャーナルの版の選択               |
| ジャーナルを書き直す手段を渡す                                      | 操作の適用と、`replaced`・`applied` を記録する時点       |
| 本体が終わったら `committed` にし、バックアップとジャーナルを消す   | 新しい manifest の組み立てと書き込み（本体の最後に行う） |
| `Exception` を捕まえて `recover_transaction` を呼び、例外を包み直す | `OSError` を包むときの文言（引数で渡す）                 |

続けて、`execute_remove_locked` の「どの entry をどう外すか」の選別を別の関数に出す。

### 先に足すテスト

今あるテストは「manifest の書き込みで失敗」が中心で、適用の途中と `committed` の後は手薄。分ける前のコードで通ることを確かめてから始める。

| 経路             | 適用の途中で失敗                                                                    | `committed` の後、片付けで失敗 |
| ---------------- | ----------------------------------------------------------------------------------- | ------------------------------ |
| コピーの設置     | ある（`test_later_target_failure_rolls_back_earlier_target`。既存の置き換えは足す） | 足す                           |
| 削除             | 足す（2 件目の移動で失敗し、1 件目が戻る）                                          | 足す                           |
| リンクの設置     | 足す（退避した後、リンクの作成で失敗）                                              | 足す                           |
| フックのファイル | 足す（2 件目の書き込みで失敗し、1 件目が戻る）                                      | 足す                           |

ほかに、4 経路それぞれで次を固定する。

- `OSError` を包んだ文言。今のテストは包む側の文言を見ていない
- 復旧も失敗したときの `transaction recovery stopped`
- `KeyboardInterrupt` ではその場で復旧せず、ジャーナルが残る。次の `recover_transaction` で元に戻る

失敗は `shutil.rmtree`・`Path.unlink`・`os.replace` など、モジュール名に依存しない層で起こす。`installer._remove_directory` などを差し替えると、片付けが `transaction.py` に移った後は効かない。片付けの失敗では復旧が同じ片付けをやり直すので、元の例外を見るテストは 1 回だけ、`transaction recovery stopped` を見るテストは続けて失敗させる。

## 読むべきファイル・実行推奨Grep

**復旧の契約を確認するため（優先度: 高）**

- 読む: `skill_tools/install/transaction.py`・`installer.py`・`link_install.py` — 全体
- 読む: `skill_tools/install/state.py` — パスの検査（`_safe_project_entry_path` と `_safe_state_path` の違い）
- 読む: `docs/safety.md` の Safety — 利用者に約束している復旧の動き

**既存のテストの差し替え方を確認するため（優先度: 高）**

- 読む: `tests/test_link_install_recovery.py`、`tests/test_installer.py` の 221 行目以降、`tests/test_hooks_update_remove.py` の `test_failed_commit_restores_every_file`
- Grep: `setattr\((installer|link_install|transaction)`（対象: `tests/`）

## 触るファイル

- 変更: `skill_tools/install/transaction.py` — 枠を足し、`execute_file_transaction` をそれに載せる
- 変更: `skill_tools/install/installer.py`・`link_install.py` — 枠に載せ、選別を関数に出す
- 新規: `tests/test_transaction_failures.py` — 上の表のテスト

## 決定事項・注意点／落とし穴

| 決定                                                                            | 理由                                                                                                                                   |
| ------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| manifest の書き込みは枠に入れない                                               | テストが `installer.write_manifest` などモジュールごとの名前を差し替えて失敗を起こす。呼び出し側に残せば、既存のテストを直さずに使える |
| 成功時の片付けと、`recover_transaction` の `committed` の片付けを同じ関数にする | どちらも「操作の種類を見てバックアップを消す」で、消すパスも検査も同じ                                                                 |
| `recover_transaction` の巻き戻しの処理は変えない                                | このステップの対象は書く側だけ。古い版のジャーナルの復旧に影響させない                                                                 |

4 経路で残す違い（そろえない）:

- ジャーナルの版。コピーは 1、フックのファイルは 3、リンクの設置は 4。削除は、リンクを含めば 4、含まなければ 1。古い skill-tools が読めるかどうかに関わる。
- バックアップの場所。フックのファイルは state ディレクトリから、ほかはプロジェクトからの相対。
- 記録の時点。リンクの設置は、退避した直後（リンクを作る前）に `replaced` を記録する。コピーの設置は、新しいディレクトリを置いた後。フックのファイルは、書いた後に `applied`。復旧はこの時点を前提に、あいまいな状態なら止まる。
- コピーの設置は、適用の前にもジャーナルを書き直す（staging したファイルの hash）。
- `OSError` の文言。`could not replace skill directory`、`could not remove managed skill directory`、`could not create skill link`（外側は `links`）、`could not update managed hook files`。

注意:

- 捕まえるのは `Exception` だけ。`BaseException` や `finally` にすると、Ctrl-C でも復旧が走って動きが変わる。
- 最初のジャーナルの書き込みは、捕まえる範囲の外に置く。今も、ここで失敗したら復旧を呼ばない。
- `committed` を書いた後の失敗でも `recover_transaction` を呼び、片付けを続けてから例外を出す。変更は巻き戻さない。
- `committed` の書き込み自体が失敗したときは、ディスク上は `applying` のままなので巻き戻る。枠はメモリ上の `phase` で分岐せず、必ず `recover_transaction` にディスクのジャーナルを読ませる。
- 例外の連鎖（`from exc`）を保つ。`InstallError` はそのまま、`OSError` は包み、それ以外はそのまま出す。
- 外側の `try`（`InstallError` は素通し、`OSError` は包む）は残す。枠に入る前の失敗を包んでいる。`execute_file_transaction` には外側の `try` が無く、枠に入る前の `OSError` はそのまま出る。足さない。
- `execute_file_transaction` は、ジャーナルを書く前に `validate_manifest` を済ませている。この順序を保つ。

### 完了の確認

- `tools/skill-tools` で `uv run pytest -q` が全部通る。既存のテストは直さない。直す必要が出たら、動作が変わった疑いとして調べる。
- `transaction recovery stopped` を書いている箇所が `skill_tools/` の中で 1 か所になる。
- `just analyze` で `execute_remove_locked`（27）と `_execute_install_locked`（18）の認知的複雑度が下がっている。

## ルール更新ポイント

- 規約の文書は変えない。`docs/safety.md` が書く動きはそのまま。
- 内部のリファクタリングだけなので、`CHANGELOG.md` には書かず、版はフックの自動バンプに任せる（`tools/skill-tools/AGENTS.md` の規則）。

## 計画との差分

- 2026-12-21: `InstallError` と `OSError` 以外の例外が、巻き戻しの後そのまま出ることもテストで固定した。リンクの作成の失敗だけは、`link_install.create_dir_link` を差し替えて起こす（呼び出しは `link_install.py` に残り、Windows では別の API を使うため）。
- 結果: 857 → 881 成功・4 スキップ。既存のテストは直していない。`execute_remove_locked` と `_execute_install_locked` は認知的複雑度の指摘（15 超）から消えた。`execute_link_install_locked`（17）と `execute_file_transaction`（24）はまだ指摘に残る。

## 進め方

- **実行主体**: メインのエージェント。復旧の順序の判断が要るので委任しない。
- **TODO化**: 3 コミット（テストの追加／枠への置き換え／削除の選別の切り出し）。置き換えは 1 経路ずつ行い、そのつどテストを流す。
