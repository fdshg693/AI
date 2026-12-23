---
type: Plan
status: implementing-in-progress
steps:
  01-research-analysis: done
  02-fetch-and-index: done
  03-public-surface: done
  04-symbol: done
  05-diff: done
  06-skill-and-registration: done
  08-diff-and-symbol-gaps: done # Step 6 の検証で見つかった課題。07 より先に行う
  07-runtime-import: done
  99-wrap-up: paused # 報告済み。プランを削除してよいかの返事待ち
---

# npm パッケージの取得と索引（`npminspect`）実装プラン - 概要

## 要件

- [pyinspect](../../tools/pyinspect/README.md) と同じ仕組みを npm パッケージに用意する。公開されている tarball を取得し、メタデータ・ファイルツリー・公開名・シグネチャを `index.md` に残して、エージェントが一次ソースとして読めるようにする。
- 使い勝手を pyinspect にそろえる。stdout はパスだけ、キャッシュ済みの版は通信なし、`--symbol`・`--diff`・`--refresh`・`--import`、終了コードの意味が同じ。
- エージェントが使いどころを判断できるように、使い方スキルを付ける。

### やらないこと

- pyinspect の変更・改名・共通ライブラリ化
- npm 公式レジストリ以外（`.npmrc` の私設レジストリ・認証、JSR、git / URL / ローカルの tarball）
- 版の範囲指定（`^1.2.0`）の解決、lockfile の解析
- tarball の中身の解釈・要約、破壊的変更かどうかの判定
- GitHub Release での配布（`release: true`）。pyinspect も対象外

## 前提になる事実

2026-12-24 に、レジストリの応答と、実際の tarball を TypeScript の Compiler API で読む試作で確かめた。

| 事実                                                                                                                                                                                                                   | 使うステップ |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------ |
| `GET /<name>/<version または dist-tag>` は 1 版分だけを返す。`GET /<name>` は全版分で、`typescript` では 16 MB ある                                                                                                    | 2            |
| 版が無いときもパッケージが無いときも 404。本文は前者が `version not found: <版>`、後者が `Not Found`                                                                                                                   | 2            |
| メタデータに圧縮サイズは無い。あるのは展開後の `dist.unpackedSize` で、古い版（`lodash@1.0.0`）にはそれも無い                                                                                                          | 2            |
| tarball の先頭フォルダは `package/` とは限らない（`@types/node` は `node/`）                                                                                                                                           | 2            |
| PyPI の yanked に当たるのは `deprecated`（文字列）。取得は普通にできる（`request`）                                                                                                                                    | 2            |
| `typescript` の latest は 7.1.2 で、`.` の export は版情報だけ。解析 API は `./sync` などに移り、OS ごとのネイティブのパッケージに依存する。従来の JS の API があるのは 6.0.3 まで                                     | 1, 3         |
| 6.0.3 の型チェッカーで `zod`・`ai`・`hono`・`commander`・`@types/node` を読むと、1 パッケージ約 1 秒・約 200 MB。公開名の数は、5.9.3 でも試した 3 つで同じだった                                                       | 3            |
| バンドルされた型定義（`ai` の `dist/index-gE3uGlDW.d.ts`）でも、再 export を定義の行まで辿れる                                                                                                                         | 3, 4         |
| 依存は取得しないので、依存からの再 export は解決できない（`ai` の `.` では 577 件中 75 件）                                                                                                                            | 3            |
| `@types/node` は `declare module "fs"` の形で、入口のファイルからは公開名が取れない。`lodash` は型定義が無く、関数の中で代入するので公開名が 0 件になる。`react`・`express`・`semver` のような普通の CommonJS は辿れる | 1, 3         |
| 型定義から実装の場所が分かるとは限らない。`ai` は `.d.ts.map` と `src/` を同梱、`zod` は `src/` だけ、`hono` と `commander` はどちらも無い。無いときも、`.` の JS を型チェッカーで読めば多くは辿れる                   | 1, 4         |

## 実装ステップ

1. [01-research-analysis.md](01-research-analysis.md) — 解析方法の残りの不明点を確かめ、Step 2〜5・7 に反映する
2. [02-fetch-and-index.md](02-fetch-and-index.md) — パッケージの雛形、取得・展開・キャッシュ・索引（公開名を除く）、CI
3. [03-public-surface.md](03-public-surface.md) — 公開名・定義の場所・シグネチャの静的解析
4. [04-symbol.md](04-symbol.md) — `--symbol`
5. [05-diff.md](05-diff.md) — `--diff`
6. [06-skill-and-registration.md](06-skill-and-registration.md) — 使い方スキル、`registry/` の登録、既存スキルとの境界
7. [08-diff-and-symbol-gaps.md](08-diff-and-symbol-gaps.md) — `--diff` と `--symbol` の見落としの修正
8. [07-runtime-import.md](07-runtime-import.md) — `--import`
9. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

Step 6 まで終われば、静的な機能だけで使い始められる。`--import` は危険が大きく、使う場面も少ないので最後に置いた。

## 組み替えの記録

- 2026-12-24 Step 6 の検証で CLI の見落としが 2 件見つかり、`08-diff-and-symbol-gaps` を Step 7 の前に足した。組み替え前: `227a64f`

## 主要な決定事項

| 決定                                                                                              | 理由                                                                                                                                                                                                                                                                         |
| ------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| pyinspect を拡張せず、TypeScript 製の別 CLI `npminspect` を `tools/npminspect/` に作る            | 公開面の解析には TypeScript の API が要る。コマンド名だけでどちらのレジストリかが決まる。`tools/pyinspect` を動かすとインストールパスが変わるので、新しいカテゴリも作らない                                                                                                  |
| 出力契約・終了コード・`index.md` の節の順は pyinspect に合わせ、コードは共有しない                | 使う側の覚えることを減らす。言語が違うので、共有できるのは仕様だけ                                                                                                                                                                                                           |
| 解析は `typescript` 6.0 系の Compiler API（型チェッカー）で行う                                   | `exports` の解決、再 export、継承、宣言の結合を任せられる。pyinspect の `surface.py` のような名前解決を自作しなくてよい。7 系の API は速いが、OS ごとの実行ファイルを別プロセスで動かすので使わない（Step 1 で確認。6.0 系で読めない構文は、試した 35 パッケージに無かった） |
| 索引は、キャッシュに残したファイルから毎回作り直す                                                | 解析を直した後も、古いキャッシュに古い索引が残らない。pyinspect も命中のたびに作り直す                                                                                                                                                                                       |
| 静的解析では、パッケージのコードもライフサイクルスクリプトも実行しない                            | pyinspect と同じ安全性                                                                                                                                                                                                                                                       |
| 設定は規約どおりレイヤー設定（環境変数 → `.npminspect.toml` → グローバル → 既定値）にする         | [tool-conventions](../../maintenance/docs/tool-conventions.md) が新しい CLI に求めている。pyinspect の固定パスの `.env` は古い方式                                                                                                                                           |
| 相対パスの基準は cwd ではなく git ルート。stdout のパスは、cwd の下なら相対、それ以外は絶対で出す | 前者は同じ規約の決まりで、pyinspect（cwd 基準）との意図した差。サブディレクトリから実行しても、出たパスをそのまま開ける                                                                                                                                                      |
| 設定の表示はサブコマンドではなく `--show-config` にする                                           | `config` という npm パッケージが指定できなくなるのを避ける                                                                                                                                                                                                                   |

## 変更/新規ファイル一覧

各ファイルの役割は各ステップを参照。

### 新規

- `tools/npminspect/` — CLI 本体（`src/`・`tests/`・マニフェスト・README 一式）
- `tools/_plugin/my-tools/skills/inspecting-npm-packages/` — `SKILL.md`・`README.md`

### 変更

- アンブレラ: `pnpm-workspace.yaml`、`pnpm-lock.yaml`、`registry/repo-tools.yaml`、`registry/device-setup.yaml`、`skill-tools.example.yaml`、`.github/workflows/umbrella-check.yml`、`maintenance/docs/tools-directory-layout.md`、`maintenance/plugin/skills/discovering-skills/`（2 ファイル）
- `tools/`: `README.md`、`_plugin/my-tools/skills/` の `use-context`・`grep-app`・`inspecting-python-libraries`

## ルール更新ポイント

- 実装規約と利用者向けの契約は `tools/npminspect/README.md` に書く（各ステップで、そのステップの分を足す）。
- 配置の規約は `maintenance/docs/tools-directory-layout.md` の例に 1 語足すだけ（Step 6）。
- `typescript` を 6 系に留める理由は README に書く。月次更新は範囲内の更新だけなので、`registry/versions.yaml` には足さない。

## 進め方

- **実行主体**: 全ステップをメインエージェントが順に進める。Step 3〜5 は同じ解析モジュールに積み上げるので並行させない。
- `tools/` の変更は、サブモジュールでコミットしてからアンブレラのポインタを更新する。`package.json` の依存を変えたら、`pnpm-lock.yaml` をポインタと同じアンブレラのコミットに手で入れる。直すフックは無く、ずれるとサイトの CI の `--frozen-lockfile` が落ちる（[committing](../../maintenance/plugin/skills/committing/SKILL.md)）。
