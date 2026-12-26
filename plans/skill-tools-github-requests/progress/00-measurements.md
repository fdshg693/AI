---
type: Plan Progress
---

# プラン作成時の測定（2026-12-26）

トークン無しの Mac から測った。サイズと時間は `codeload.github.com` に commit を指定した 1 回の結果。

## 書庫

| リポジトリ      | 圧縮後  | 展開後  | ファイル数 | 秒  |
| --------------- | ------- | ------- | ---------- | --- |
| AI              | 1.28 MB | 4.5 MB  | 490        | 1.2 |
| AI-skills       | 8.14 MB | 30.4 MB | 829        | 2.3 |
| AI-tools        | 1.48 MB | 5.5 MB  | 848        | 1.1 |
| AI-agent-compat | 0.66 MB | 2.6 MB  | 394        | 0.8 |
| AI-site         | 0.10 MB | 0.3 MB  | 127        | 0.6 |
| AI-workflow     | 0.47 MB | 1.7 MB  | 333        | 1.6 |
| AI-infra        | 0.22 MB | 0.8 MB  | 153        | 0.6 |
| AI-templates    | 0.39 MB | 1.3 MB  | 371        | 0.7 |
| AI-mcps         | 0.36 MB | 1.4 MB  | 319        | 0.7 |
| AI-experiments  | 0.01 MB | 0.02 MB | 11         | 0.5 |
| 合計            | 13.1 MB | 48.5 MB | 3875       | 10  |

- 10 リポジトリの全ファイルが書庫に入っており、計算した blob sha は手元の clone の `git ls-tree` と一致した。
- 読み取りと sha の計算は、一番大きい AI-skills でも 0.05 秒。
- `.gitattributes` は `* text=auto eol=lf` と binary の指定だけで、`export-ignore`・`export-subst` は無い。リンク（mode 120000）も無い。

## API の枠

`https://api.github.com/rate_limit` の `core.used` で見た。

- `github.com/<owner>/<repo>/archive/<commit>.tar.gz` を 3 回、`codeload.github.com` を 20 回取っても 0 のまま。
- tree を 1 回取ると 1 増えた。1 回 0.45 秒。
- API の `/tarball/<commit>` も 1 回では増えなかった。文書に根拠が無いので、これには頼らない。

## コマンドが参照するリポジトリ

local source の `read_file` と `list_files` を記録した。リポジトリの数に commit の 1 回を足したものが、Step 2 の後の API の回数になる。

| コマンド                                | 参照するリポジトリ                                           |
| --------------------------------------- | ------------------------------------------------------------ |
| `skills install task-tracker --dry-run` | アンブレラ・site・tools・agent-compat・skills・workflow（6） |
| `templates install plans --dry-run`     | 上の 6 つと templates（7）                                   |
| `templates list`                        | アンブレラ・templates（2）                                   |
| `hooks list`                            | アンブレラ・agent-compat（2）                                |
| `tools list`                            | アンブレラ・agent-compat・tools・workflow（4）               |

`--dry-run` で測ったので、実際の導入が別のリポジトリを読まないかは Step 2 の実測で確かめる。

## 公式文書

- 未認証の REST API は、IP アドレスごとに 1 時間 60 回: <https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api>
- 未認証の制限は、HTTPS の clone・REST API・`raw.githubusercontent.com` に及ぶ。数値は書かれていない: <https://github.blog/changelog/2025-05-08-updated-rate-limits-for-unauthenticated-requests/>
- commit を指定した書庫の中身は、いつ取っても同じ。圧縮のしかたは変わりうる: <https://docs.github.com/en/repositories/working-with-files/using-files/downloading-source-code-archives>
- 書庫の REST API はリダイレクトで返る。private リポジトリではリンクが 5 分で切れる: <https://docs.github.com/en/rest/repos/contents>

書庫の URL に制限の数値は見つからなかった。制限に当たったときは blob API へ切り替わる。

## トークンとリダイレクト

Python 3.13.9 の urllib で、別ホストへの 302 を試した。`add_header` で付けた `Authorization` は転送先に届き、`add_unredirected_header` で付けたものは届かなかった。
