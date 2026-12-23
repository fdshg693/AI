# Step 4: 実パッケージでの確認

2026-12-23、Windows。出力先はリポジトリの外の一時フォルダ。

## 索引

| パッケージ      | バイト数 | 深さで畳まれたか          |
| --------------- | -------- | ------------------------- |
| openai 3.76.1   | 21,682   | 畳まれた（全体は 381 行） |
| numpy 2.5.5     | 46,676   | いいえ（テストの行だけ）  |
| pydantic 2.14.4 | 22,962   | いいえ                    |
| httpx 0.28.1    | 8,801    | いいえ                    |

## 継承

どれも終了コード 0 で、出た場所は定義元のクラスのソースだった。

| 引いた名前                                       | 定義したクラス                     |
| ------------------------------------------------ | ---------------------------------- |
| httpx `AsyncClient.build_request`                | `BaseClient`（`_client.py:340`）   |
| sqlalchemy `sqlalchemy.Select.execution_options` | `Executable`（`sql/base.py:1623`） |
| pydantic `pydantic.RootModel.model_dump_json`    | `BaseModel`（`main.py:538`）       |

## 「削除」の抜き取り

新しい版のソースと `--symbol` で確かめた。

- httpx 0.27.0→0.28.1: 削除されたメンバーは 0 件。
- pydantic 2.9.0→2.14.4（10 件中 5 件）: `ConfigDict.experimental_defer_build_mode`、`EncodedStr.decode`・`encode`、`UrlConstraints.__pretty__`・`__repr_args__` は、どれも定義が無い。
- sqlalchemy 2.0.30→2.1.10（16 件中 5 件）: `ColumnCollection.add`、`SelectBase.c`・`select`、`FrozenResult.rewrite_rows`（`_rewrite_rows` に改名）は無い。`Float.scale` はクラス変数だけが消え、`NumericCommon.__init__` の `self.scale = scale` で、インスタンスでは今も使える。

抜き取り以外では、`UrlConstraints.__repr__` も `dataclass` が作るので使える。どちらも静的に見ないものなので、README に書いた。

## 差分の大きさ

| 比較                     | 見直し前 | 見直し後 |
| ------------------------ | -------- | -------- |
| httpx 0.27.0→0.28.1      | 26,677   | 26,677   |
| pydantic 2.9.0→2.14.4    | 39,203   | 39,203   |
| sqlalchemy 2.0.30→2.1.10 | 127,638  | 48,604   |

sqlalchemy は、メンバーの一覧を除いても約 41,000 バイトある（公開名の変更が 21,702、ファイルの変更が 11,333）。件数の上限を下げるだけでは、収まる前に名前そのものが消えるので、名前を残してシグネチャを省く形にした。見直し後は、公開名の変更 64 件のうち 60 件が詳細つきで、メンバーの追加 111 件と変更 231 件（表示は 200 件まで）は名前だけになる。

48,000 バイトは LF での大きさ。Windows では改行が CRLF になる分だけ、ファイルは大きくなる。

## 時間

sqlalchemy の `--diff`（両方の版が取得済み、起動を含む、3 回ずつ）。

- Step 3 の前（`9ddbbaf`）: 3.7〜3.9 秒
- Step 3 の後: 4.1〜5.7 秒（約 1.1〜1.5 倍）
- 上限を足した後: 2.9〜3.0 秒。別の時に測ったので、前の 2 つとは比べられない。遅くなってはいない。
