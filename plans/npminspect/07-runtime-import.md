---
type: Plan Step
---

# Step 7: `--import`

> [06-skill-and-registration.md](06-skill-and-registration.md) の続き。Step 1 の調査結果は反映済み。

## やること

`--import` を付けたときだけ、一時ディレクトリに依存ごと入れて実際に import し、実行時の公開名を索引の最後の Import 節に書く。型定義の無い CommonJS（`lodash` など）で、静的に取れない名前を知るための機能。

## 読むべきファイル・実行推奨Grep

**隔離の範囲・制限時間・失敗の扱いを合わせるため（優先度: 高）**

- `tools/pyinspect/pyinspect_core/importer.py`、`inspect.py` の `_run_import`・`_import_is_cached`
- `tools/pyinspect/README.md` の `--import` の説明と、取得の方針 6
- `tools/pyinspect/tests/test_importer.py`

**待機期間の決まりを確認するため（優先度: 中）**

- `maintenance/docs/dependency-policy.md`

## 触るファイル

### 新規

- `tools/npminspect/src/importer.ts`・`tests/importer.test.ts`

### 変更

- `tools/npminspect/src/cli.ts`・`src/inspect.ts`・`src/index-file.ts`・`src/cache.ts`・`src/config.ts`・`README.md`
- `tools/_plugin/my-tools/skills/inspecting-npm-packages/SKILL.md`

## 決定事項・注意点／落とし穴

- 既定では動かさない。対象と依存のコードが利用者と同じ権限で動くことを、`--help`・README・スキルに書く。隔離されるのは `node_modules` だけ。
- 導入は `pnpm add ./package.tgz --ignore-scripts`。同じ一時ディレクトリに次の `pnpm-workspace.yaml` を置く。親の workspace と利用者の設定（`.npmrc`・pnpm のグローバル設定）より優先されることを pnpm 12.29 で確かめた。

  ```yaml
  packages: []
  registries:
    default: https://registry.npmjs.org/
  minimumReleaseAge: 10080
  ignoreScripts: true
  storeDir: <一時ディレクトリ>/store
  cacheDir: <一時ディレクトリ>/cache
  packageImportMethod: copy
  ```

- 環境変数 `pnpm_config_*` はこのファイルより優先される（`pnpm_config_registry` で確認）。子プロセスに渡す環境から、`pnpm_config_` と `npm_config_` で始まるものを大文字と小文字を問わず除く。
- store を分けて複製にするのは、import したコードが、ハードリンク越しに利用者の store を書き換えないようにするため。
- ライフサイクルスクリプトは必ず無効にする。スクリプトで作るネイティブのモジュールが要るパッケージは失敗してよい。
- 対象は、キャッシュの `package.tgz` を渡す。依存は公開から 7 日以上のものだけにする。tarball で渡す対象そのものには待機がかからない。公開直後の依存を固定しているパッケージ（`ai` の latest）は `ERR_PNPM_NO_MATURE_MATCHING_VERSION` で失敗する。待機は緩めず、終了コード 5 の理由に「依存が公開から 7 日未満」と書き、古い版を試すよう案内する。
- 一時ディレクトリは OS の一時領域に作る。リポジトリの中に作ると、親の workspace に組み込まれる。
- 対象の入口は `--module <サブパス>` で選び、省略時は `.`。`--module` だけを渡したら終了コード 2。
- import は別プロセスで行い、制限時間は導入 300 秒・import 60 秒。Windows では子プロセスの木ごと止める。import 中の標準出力が結果に混ざらないよう、結果はファイルで受け取る。
- 名前空間のキーと、CommonJS なら `default` のキーも書く（`lodash` は名前空間のキーが `default` だけで、名前はその中にある）。Node が足す `module.exports` のキーは除く。
- 失敗は終了コード 5 で、理由を 1 行書く。索引のパスは出す。成功した結果だけを別のファイルに保存し、索引の Import 節はそこから作る。同じ入口なら再利用する。
- `--symbol`・`--diff` とは同時に使えない（終了コード 2）。

## 実行中に判明した変更

- 古い pnpm は知らない設定を黙って無視しうるので、12 未満なら導入せずに終了コード 5 にする。
- import で解決できない入口（`exports` の無いパッケージの `./fp` など）は、require で探す。
- 成功の保存先は `imports.json`（入口ごと）。失敗は、その回の索引にだけ書く。

## ルール更新ポイント

- `README.md` に `--import` の節を、`SKILL.md` に使う条件（`Partial` のときだけ）を足す。

## 作業単位

- [x] 導入・import・索引への反映・README
- [x] スキルの更新

## 進め方

- **実行主体**: メインエージェント。
- 検証: `lodash`（CommonJS）・`zod`（ESM）・`postinstall` を持つパッケージ（スクリプトが動かないこと）・import で終わらないテスト用パッケージ（制限時間で止まること）で確かめる。
