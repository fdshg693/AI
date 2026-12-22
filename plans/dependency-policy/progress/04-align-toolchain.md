# Step 4 の実施記録（2026-12-22、Windows）

## 選んだ版

| 対象       | 前                                  | 後                              | 公開日     |
| ---------- | ----------------------------------- | ------------------------------- | ---------- |
| uv         | 指定なし（手元は 0.11.32）          | 0.13.15                         | 2026-12-12 |
| pnpm       | 11.15.0                             | 12.29.0                         | 2026-12-10 |
| Node       | 手元 26.5.0、CI とイメージは 22・24 | 手元 26.15.0、ほかは 26・24・22 | 2026-12-07 |
| gh-aw      | 宣言なし                            | v0.82.13（生成物と同じ）        | —          |
| `pr-agent` | `@main`                             | 0.51.0 のイメージのダイジェスト | 2026-11-30 |

## pnpm 12

- `pnpm-lock.yaml` は 2 つとも、先頭に pnpm 自身を記録する節（177 行）が増えただけ。消えた行は無く、依存の版は同じ。
- `koffi` はロックに無かったので、`allowBuilds` の未記入の行を消した。
- `pnpm install` が「承認待ち」として `ai` と `dotenv` のスキルを表示する。終了コードは 0 で、CI は止まらない。承認はしていない。
- `@sap/xsenv`（`@cline/agents` の間接の依存）が、Node 26 は対象外と警告する。`bridge` のテストは Node 26 で通った。

## 検証

| 対象                                          | 結果                                                                                                  |
| --------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Python の全メンバーと `maintenance/scripts`   | uv 0.13.15 で実行。失敗は 28 件で、件数も内訳も [Step 3](03-pin-artifacts.md#テスト) と同じ既知のもの |
| `uv lock --check`                             | 差分なし                                                                                              |
| `openrouter`・`openrouter-site`・`refresher`  | Node 24.22.3 で型検査・テスト・ビルドが成功                                                           |
| `tools-site`・`aim2`・`pwq`・`pwdo`・`bridge` | Node 26.15.0 で、それぞれにある型検査・テスト・ビルドが成功                                           |
| `skills-site`                                 | pnpm 12 と Node 22.24.0 でテストが成功。ビルドは手元では未実施                                        |
| `admin-web`                                   | 型検査・テスト・イメージのビルドが成功。起動して `/` がログインへ転送し、`/api/auth/providers` が 200 |
| `dynamic_prompt` のイメージ                   | ビルドが成功（uv 0.13.15、`fastmcp` 4.2.11）                                                          |
| devcontainer のイメージ                       | ビルドが成功（Node 26.15.1、pnpm 12.29.0、uv 0.13.15）                                                |
| `tool-release.yml` の Node の手順             | `openrouter` と `linear-cli` を単独で取り出し、同じコマンドで tgz まで作れた                          |
| gh-aw                                         | 再コンパイルしても `.lock.yml` に差分なし                                                             |
| `pr-agent` のダイジェスト                     | `gh attestation verify` に合格。PR のコメントからの起動は未確認                                       |

## CI とマージ

- [AI-tools#20](https://github.com/fdshg693/AI-tools/pull/20)・[AI-mcps#7](https://github.com/fdshg693/AI-mcps/pull/7)・[AI-workflow#16](https://github.com/fdshg693/AI-workflow/pull/16)・[AI#27](https://github.com/fdshg693/AI/pull/27) を `main` に入れた。アンブレラの PR と `main` の CI はすべて成功し、3 つのサイトもデプロイされた。
- Linux の CI では、手元（Windows）の既知の失敗 28 件は起きず、全メンバーが成功した。
- CI が使った版: Node 26.15.0・24.24.0・22.24.0、pnpm 12.29.0、uv 0.13.17（範囲の最新なので、公開から 6 日の版が入った）。
- `tool-release.yml` は成功し、Python 製 CLI の Release が 9 件出た。Node のパッケージは新しい版が無かったので、その手順は CI では動いていない。

## admin-web のデプロイ

`terraform plan` の差分は `admin-web` のイメージ 1 件だけで、適用後の `plan` は差分なし。

| 確認         | 結果                                                                                                                                                                   |
| ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| リビジョン   | `dynamic-prompt-admin-00003-mmv` から `dynamic-prompt-admin-00004-nlf` へ切り替わり、通信の 100% を受けている                                                          |
| ダイジェスト | Cloud Build の出力と一致（`sha256:f269cefd…`）。前のリビジョンは `sha256:1e4977fb…`                                                                                    |
| 起動         | 新しいリビジョンのログにエラーは無い                                                                                                                                   |
| IAP          | `/login`・`/dashboard`・`/api/vocab/1` とも、IAP がサインインを求めた。`task cloud:admin:check` は、この端末では `curl` を見つけられず失敗したので、手で同じ条件を見た |
| 画面         | サインイン後の画面は未確認                                                                                                                                             |
