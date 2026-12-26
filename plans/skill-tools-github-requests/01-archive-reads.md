---
type: Plan Step
---

# Step 1: ファイルの中身を書庫から読む

> [00-overview.md](00-overview.md) の Step 1。

## やること

`GitHubSource` が、あるリポジトリのファイルを初めて読むときに、そのリポジトリの commit の書庫を 1 回だけ取り、以後の読み取りをメモリ上の中身で返すようにする。tree の取得は変えない。

## 読むべきファイル・実行推奨Grep

**今の読み取りとエラーの形を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/source/__init__.py` の `GitHubSource` — `_load_tree`・`read_file`・`_read_blob`・`_request_json`（トークンの付け方、403 の文言）
- 読む: `tools/skill-tools/skill_tools/source/github_tree.py` — 別モジュールへの切り出し方と、パスの検査

**テストの偽の GitHub を直すため（優先度: 高）**

- Grep: `_request_json` を `tools/skill-tools/tests` で — 差し替えは 3 ファイルに散らばり、sha は `blob-0` のような実在しない値
- 読む: `tools/skill-tools/tests/test_source_catalog.py`・`test_templates_catalog.py`・`test_templates_install.py` の該当テスト — blob の要求数を数えているものがある

**古くなる説明を見つけるため（優先度: 中）**

- Grep: `GITHUB_TOKEN|one file per|per template|per skill|per file|API を 1 回|2ファイルを取得` を `tools/skill-tools/{skill_tools,docs}` で

## 触るファイル

パスは `tools/skill-tools/` から。

- 新規: `skill_tools/source/github_archive.py` — 書庫の URL の組み立て・取得・tar の読み取り・blob sha の計算
- 新規: `tests/test_github_archive.py` — 下の「テストで確かめること」
- 変更: `skill_tools/source/__init__.py` — `GitHubSource` の読み取りを書庫優先にする。tree の各項目から、リポジトリと commit を引けるようにする
- 変更: `tests/conftest.py` — 本物の blob sha と tar.gz を返す偽の GitHub。API と書庫の要求を別々に記録する
- 変更: `tests/test_source_catalog.py`・`tests/test_templates_catalog.py`・`tests/test_templates_install.py` — 上の偽の GitHub に乗せ換え、要求数の期待値を直す。不正な tree を渡すテストの偽の応答は残してよいが、書庫の取得も差し替える
- 変更: `tests/test_projects_recording.py` — 1 件が本物の GitHub に接続していたので、local source の設定を使わせる
- 変更: `skill_tools/cli/templates_cmd.py`（`templates list` の説明）・`skill_tools/cli/templates_bundle.py`・`skill_tools/cli/needs_notice.py`・`skill_tools/cli/status_cmd.py`（コメント） — 「1 件に 1 リクエスト」という説明を直す。動きは変えない
- 変更: `docs/safety.md`・`docs/index-and-search.md`・`docs/needs.md`・`docs/hooks.md`、`docs/cli-reference.md`（`help_doc --write` で生成）
- 変更: アンブレラの `registry/repo-hooks.yaml` — 「2 ファイルを取得するだけ」というコメントがあれば直す。ポインタ更新と同じコミットに入れる
- 変更: `CHANGELOG.md`・`pyproject.toml` — パッチ版を 1 つ上げる（着手時の `HEAD` の次の版）

## 決定事項・注意点／落とし穴

**URL とトークン**

- トークンが無いときは `https://github.com/<owner>/<repo>/archive/<commit>.tar.gz` を使う。公式文書にある URL で、API の枠を減らさないことを確かめた。`codeload.github.com` は文書に無いので直接は書かない。
- トークンがあるときは REST API の `/repos/<owner>/<repo>/tarball/<commit>` を使う。private リポジトリの書庫を取る方法として文書にあるのはこちら。
- どちらもリダイレクトする。urllib は、普通に付けた `Authorization` をリダイレクト先の別ホストにもそのまま送る（Python 3.13 で確認済み）。書庫の要求では `add_unredirected_header` で付ける。
- 同じホストへの転送でも `Authorization` は落ちる。改名した private リポジトリでは書庫が取れず、blob API に切り替わる。中身は正しいので、これ以上は手当てしない。
- ref ではなく、必ず解決済みの commit を渡す。書庫の先頭のディレクトリ名（`AI-<commit>/`）は形式に頼らず、最初の 1 階層を落とす。

**中身の扱い**

- 書庫はディスクに展開しない。通常ファイルだけをメモリで読み、tree にあるパスで blob sha が一致したものだけを使う。これで、書庫の中の `..` やリンクが書き込みにつながらない。
- 書庫のファイルが tree に無い・sha が違う・tree にあるのに書庫に無いときは、そのファイルだけ blob API で読む。黙って飛ばさない。
- 今のメモリ使用量は、一番大きい `skills` で展開後 約 30 MB。

**失敗したとき**

- 書庫の HTTP エラー・タイムアウト・壊れた tar では、そのリポジトリの読み取りを blob API に切り替え、同じ実行の中で書庫を取り直さない。切り替えた事実と理由は標準エラーに 1 行だけ出す（出さないと、遅くなった・403 になった原因が分からない）。`--json` の標準出力には混ぜない。
- 書庫が大きすぎるとき（圧縮後 200 MB・展開後 1 GB を上限にする）も同じ扱い。利用者は任意のリポジトリを source に指定できるので、上限なしにメモリへ読まない。読みながら数え、`Content-Length` には頼らない。
- blob API に切り替えた後の 403 の文言（`set GITHUB_TOKEN`）は今のまま。

**テストが本物の GitHub に接続しないようにする**

- 今の偽の応答は `_request_json` しか差し替えない。書庫の取得が素通りすると本物へ接続し、失敗しても blob API に切り替わって通るので気づけない。`conftest.py` で `urllib.request.urlopen` を既定で失敗させ、要るテストだけが差し替える。この失敗は、切り替えの対象にならない例外（`AssertionError` など）にする。

**テストで確かめること**

- 書庫からの読み取りが blob API と同じバイト列を返し、blob の要求が 0 回になる
- 書庫の要求は、リポジトリごとに 1 回だけ
- sha の不一致・書庫に無いファイル・壊れた tar・HTTP エラー・上限超えで、blob API に切り替わる
- リダイレクト先に `Authorization` が送られない
- トークンの有無で URL が変わる

## 実行中に判明した変更

- `tests/test_projects_recording.py` の 1 件が、既定の source（本物の GitHub）に接続していた。`no_network` で見つかったので直した。`127.0.0.1` への接続だけは、テストが自分で立てたサーバーのために許す。
- 実測は見込みどおり API 11 回で、4 つのコマンドすべてが 20 秒以内に終わった（[progress/01-measurements.md](progress/01-measurements.md)）。
- 作業単位 1 のコミットで版が自動で 0.31.5 に上がったので、この変更の版は 0.31.6。

## ルール更新ポイント

- `tools/skill-tools/docs/safety.md`: GitHub source の節に、書庫で読むこと・sha を照合すること・blob API へ切り替わる条件を足す。
- `docs/index-and-search.md`: `index build` の「未認証では足りない」という記述を、測り直した時間と回数に合わせて直す（3 つ目の作業単位）。

## 作業単位

- [x] テストの偽の GitHub を `conftest.py` に集め、本物の sha を返すようにする（動きは変えない）
- [x] 書庫の取得と照合を足し、`GitHubSource` をそれに切り替える。説明文・docs・CHANGELOG・版も同じコミットに入れる
- [x] トークン無しで実際の GitHub から `skills install task-tracker`・`templates install plans`・`hooks list`・`index build` を実行し、API の回数と時間を概要の表と比べて `progress/` に残す。`docs/index-and-search.md` の数値も直す

## 進め方

- **実行主体**: メインエージェント単独。
- 実測は、スクラッチのプロジェクトと別の `SKILL_TOOLS_HOME` を使い、`SKILL_TOOLS_TELEMETRY_DISABLE=1` を付ける。API の残りは `https://api.github.com/rate_limit` で見る（この確認は枠を減らさない）。
- local source と GitHub source で導入したファイルを `diff -r` で比べる。local 側は、GitHub の `main` と同じ commit の clone を使う。
