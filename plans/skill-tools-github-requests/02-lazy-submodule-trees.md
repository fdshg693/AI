---
type: Plan Step
---

# Step 2: サブモジュールの tree を必要な分だけ取る

> [00-overview.md](00-overview.md) の Step 2。Step 1 の後に行う。

## やること

`GitHubSource` を作るときに取る tree を、指定されたリポジトリの分だけにする。サブモジュールの tree は、`list_files` か `read_file` がその中を参照したときに取る。

## 読むべきファイル・実行推奨Grep

**遅延させてよい範囲を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/source/__init__.py` の `_load_tree`・`list_files`・`read_file` — 重複パス・深さ・`.gitmodules` の検査の順序
- Grep: `list_files\(` を `tools/skill-tools/skill_tools` で — ルートに広いパスを渡して全部を取らせる呼び出しが無いか

**エラーの出る場所が変わる影響を確認するため（優先度: 高）**

- Grep: `SourceError|SkillToolsError|_LOOKUP_ERRORS` を `tools/skill-tools/skill_tools` で — `SourceError` を「無い」と読み替える箇所と、`SkillToolsError` で広く捕まえる箇所
- 読む: `index/entries.py` の `collect_entries`、`hooks/catalog.py` の `load_hook_catalog`、`catalog/__init__.py` の `_site_overrides`、`cli/skills_upstream.py` の `_read_base`、`feedback/__init__.py` の対象の検索 — 今のまま遅延させると失敗が隠れるか、終了コードが変わる箇所
- 読む: `projects/fleet.py` の `exit_code_for` と `cli/__init__.py` の例外処理 — 終了コードの対応

**テストの期待値を直すため（優先度: 中）**

- 読む: `tools/skill-tools/tests/test_source_catalog.py` のサブモジュールのテスト — 生成時の例外と、tree を取る順序を固定している

## 触るファイル

パスは `tools/skill-tools/` から。

- 変更: `skill_tools/source/__init__.py` — 未取得のサブモジュールを覚えておき、参照時に取る
- 変更: `skill_tools/models.py` — 「source の一部を取れない」ことを表す例外
- 変更: `skill_tools/projects/fleet.py` — その例外を終了コード 3 にする。冒頭の説明も直す
- 変更: `skill_tools/feedback/versions.py`・`skill_tools/cli/needs_notice.py` — `SkillToolsError` で広く捕まえているので、新しい例外の扱いを決めて分ける
- 変更: `tests/test_source_catalog.py` — 遅延取得のテストを足し、既存の期待値を直す
- 変更: `tests/test_index_search.py`・`tests/test_hooks_catalog.py`・`tests/test_fb.py`・`tests/test_needs.py` — tree を取れないときの終了コードと、書き込みが無いこと
- 変更: `skill_tools/cli/__init__.py` — 例外の型を並べて終了コードを決めていた所を `exit_code_for` に任せる
- 変更: `tests/conftest.py`・`tests/test_templates_catalog.py`・`tests/test_upstream.py` — 偽の GitHub にサブモジュールへの分割と tree の失敗を足す。tree を取る時点の期待値と、`--patch` が止まることの確認
- 変更: `docs/safety.md`・`docs/index-and-search.md` — サブモジュールの扱いと、API の回数
- 変更: `CHANGELOG.md`・`pyproject.toml` — パッチ版を 1 つ上げる

## 決定事項・注意点／落とし穴

- **取る条件**: 参照するパスとサブモジュールのパスの、どちらかがもう一方の親か同じとき。空のルートを渡されたら全部を取る。入れ子のサブモジュールも同じ条件で、段ごとに判断する。
- **先に検査するものは変えない**: `.gitmodules` が無い・記載が無い・github.com 以外の URL は、通信なしで分かるので、そのリポジトリの tree を読んだ時点でエラーにする。使わないサブモジュールが理由でも止まるのは今と同じ。
- **後ろへずれるもの**: サブモジュールの tree の取得失敗・truncated・不正なパス・重複・深さの超過。参照した時点でエラーにし、一覧から黙って抜かない。使わないサブモジュールの失敗では止まらなくなる。これは利用者から見た変更なので CHANGELOG に書く。
- **例外を分ける**: 参照時に tree を取れなかったら、`SkillToolsError` を直接継承する新しい例外を出す。`SourceError` は継承しない。継承すると、次の既存の処理が失敗を読み替えてしまう。
  - `collect_entries`: テンプレートを飛ばした index を書き、終了コード 0 になる
  - `load_hook_catalog`: `CatalogError` に変わり、終了コードが 3 から 2 になる
  - `_site_overrides`: 除外の設定が無いとみなし、除外したスキルが導入の対象に入る
  - `_read_base`: `skills upstream --patch` の差分から変更が抜け、終了コード 0 になる
  - `feedback add`: 読めない種類を無視して、別の種類の対象に保存する
- **新しい例外の範囲**: 遅延させた tree の取得と検査の失敗だけ。`GitHubSource` を作るときの失敗と、1 ファイルの読み取りの失敗は、今と同じ `SourceError` のまま。
- **結果は今と同じにする**: 参照したサブモジュールを取れなければ、終了コード 3 で、何も書かずに止まる。
- **広く捕まえる箇所**: `feedback/versions.py` は版の欄を空にするだけなので止めないが、「source を読めない」という今の警告は出す。`needs_notice.py` の `source_hook_support` は、`templates install --no-deps` で書き込んだ後に初めて agent-compat を読む。ここでは止めず、フックの対応を確かめられなかったことを知らせる。
- **書き込みの前後**: `skills install`・`hooks install`・同梱品のある `templates install` は、書き込む前に一覧か中身を読み終えている（プランのレビューで確認済み）。
- **失敗した tree**: 同じ実行の中では、同じエラーを返して取り直さない。取り直すと、上限に達した後も要求が続く。
- `.gitmodules` を読むと、Step 1 によりそのリポジトリの書庫を取る。アンブレラの書庫はレジストリの読み取りにも使うので、無駄にはならない。
- サイトの除外設定（`site/skills-site/site-overrides.yaml`）を読むため、`skills` の一覧には `site` の tree も要る。概要の表の 7 回はこれを含む。

## 実行中に判明した変更

- 新しい例外の名前は `SourceUnavailableError`。`cli/__init__.py` は型ごとに終了コードを決めていて、足さないと 1 になるので直した。
- `needs_notice.py` の `hook_support` は `status` も使う。`status` は書き込まないので、今までどおり終了コード 3 で止める。警告だけで続けるのは `source_hook_support`（`--no-deps`・`skills sync`・各 `update` の最後の案内）。
- 要件を満たした。5 回続けて実行し、API は見込みどおり 7 回か 8 回、どれも 13 秒以内（[progress/02-measurements.md](progress/02-measurements.md)）。版は 0.31.9。

## ルール更新ポイント

- `tools/skill-tools/docs/safety.md`: サブモジュールの項の「リポジトリ数だけ API 呼び出しが増える」を、参照したものだけに直す。エラーになる時点と、「tree を取れない」を「ファイルが無い」と扱わない規約も書く。

## 作業単位

- [x] 新しい例外と終了コードの対応を足し、広く捕まえる箇所を分ける（まだどこからも出さない）
- [x] サブモジュールの tree の遅延取得。テスト・docs・CHANGELOG・版も同じコミットに入れる
- [x] トークン無しの実測をやり直し、概要の要件（5 回以上・20 秒以内）を満たすか確かめて `progress/` に残す

## 進め方

- **実行主体**: メインエージェント単独。
- 実測の条件は [Step 1](01-archive-reads.md#進め方) と同じ。要件を満たすかは、`skills install` と `templates install` を合わせて 5 回続けて実行して確かめる。約 40 回の API を使うので、始める前に枠の残りを見る。
