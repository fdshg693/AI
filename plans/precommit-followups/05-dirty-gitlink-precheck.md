---
type: Plan Step
status: implementing-done
---

# Step 5: 汚れたサブモジュールの gitlink を lefthook より前に止める

> [00-overview.md](00-overview.md) の続き。

## やること

アンブレラでサブモジュールの gitlink をステージしていて、そのサブモジュールに未コミットの変更があると、lefthook が最初のジョブより前（未ステージの変更の退避）で `Failed to save unstaged changes` と止まり、原因が分からない。committing の同梱ラッパー `maintenance/plugin/skills/committing/scripts/commit.py` で、`git commit` を起動する前にこの状態を検出し、どのサブモジュールが汚れているかと直し方を出して止める。

## 読むべきファイル・実行推奨Grep

**ラッパーの流れを確かめるため（優先度: 高）**

- 読む: `maintenance/plugin/skills/committing/scripts/commit.py` の `commit()`・`_refuse_forbidden()`・`format_report()`・`self_test()` — 起動前に止める既存の箇所（`_refuse_forbidden`）と、結果の出し方
- 読む: `maintenance/plugin/skills/committing/SKILL.md` のトラブル表

**検出の条件を確かめるため（優先度: 高）**

- 読む: `maintenance/scripts/repo_git.py` の `submodule_freshness_errors()` — 「未コミットの変更・未追跡ファイル」の判定（`git status --porcelain`）。lefthook が止まる条件は「追跡ファイルの変更」だけの可能性があるので、未追跡ファイルだけのときに lefthook が止まるかを実際に確かめる
- 実行: 使い捨てのアンブレラで、gitlink をステージ → サブモジュールの追跡ファイルを変更 → `git commit` で lefthook 2.1.x が止まることと、未追跡ファイルだけでは止まらないかを確かめる

**lefthook の側で手当てできないかを確かめるため（優先度: 中）**

- lefthook のドキュメント（`web-lookup` スキル）: 未ステージの変更の退避を無効にする設定や、退避より前に走る仕組みがあるか。あれば決定事項を見直す

## 触るファイル

### 変更

- `maintenance/plugin/skills/committing/scripts/commit.py` — `git commit` を起動する前に、コミットする側のリポジトリの index にステージされた gitlink（`git diff --cached --submodule=short` か `git ls-files -s` のモード `160000`）を列挙し、そのサブモジュールが汚れていれば止める。`self_test()` にこのケースを足す
- `maintenance/plugin/skills/committing/SKILL.md` — トラブル表の `Failed to save unstaged changes` をラッパーの新しいメッセージに合わせる
- `maintenance/docs/lefthook-automation.md` — 「止まったときの対処」の `Failed to save unstaged changes` の行に、ラッパーが先に止めることを足す

## 決定事項・注意点／落とし穴

| 決定                                                                   | 理由                                                                                                                                                                 |
| ---------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 検出はラッパーに置き、lefthook のジョブにはしない                      | lefthook はジョブより前に退避で止まる。ジョブにしても走らない                                                                                                        |
| ラッパーは `maintenance/scripts/repo_git.py` を import しない          | ラッパーはスキルの同梱スクリプトで、配布先にアンブレラの `maintenance/scripts` は無い。git を直接呼ぶ小さな関数を持つ                                                |
| 生の `git commit` の経路は手当てしない（ドキュメントの対処表で足りる） | エージェントは生の `git commit` を叩かない運用（[lefthook-automation](../../maintenance/docs/lefthook-automation.md)）。人が叩いたときはメッセージから対処表を引ける |

- 検出の条件は、lefthook が「一部だけステージしたファイル」を判定する元（`git status --porcelain` の XY）に合わせる。gitlink をステージしたあとでサブモジュールがさらにコミットした（`HEAD` がステージした gitlink と違う）場合も `MM` になり、同じく止まる見込みなので含める
- 検出の条件は lefthook が実際に止まる条件に合わせる。広すぎると、lefthook なら通るコミットをラッパーが止めてしまう（未追跡ファイルだけのとき、などを上の実行で確かめる）
- `git commit -a`・`git commit -- <path>` のときは、ステージ済みの gitlink ではなく、コミットに入る gitlink が対象になる。`-a` なら変更のある gitlink も入る。ラッパーが受け取る引数から判定できる範囲に限り、判定できないときは止めずに lefthook に任せる
- ラッパーはアンブレラ以外のリポジトリでも使われる。gitlink が無ければ何もしない

## 実行中に判明した変更

- lefthook は、サブモジュールに未追跡ファイルがあるだけでも止まる。検出の条件に含めた。gitlink をステージしていなければ、サブモジュールが汚れていても止まらない
- 判定は `git status --porcelain=v2` の XY とサブモジュールの状態で行う。`-a` は gitlink が入る場合だけ判定し、パス指定・`-o`・`-i`・`-p` は lefthook に任せる
- 詳細: [progress/05-implementation-notes.md](progress/05-implementation-notes.md)

## ルール更新ポイント

- `maintenance/plugin/skills/committing/SKILL.md` のトラブル表（`meta.version` はフックが上げる）
- `maintenance/docs/lefthook-automation.md`「止まったときの対処」の該当行

## 進め方

- **実行主体**: lefthook の挙動の再現とドキュメントの確認は、読み取りのサブエージェントに任せてよい（結果の採否はメイン）。実装はメインのエージェント。
- **TODO化**: 「lefthook の止まる条件の確認」「ラッパーの検出＋self_test」「ドキュメント」の 3 項目。
