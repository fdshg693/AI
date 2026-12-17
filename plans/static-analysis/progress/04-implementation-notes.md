# Step4 実装メモ

> [../04-ts-collectors.md](../04-ts-collectors.md) の実行で決めたこと・分かったこと。後続ステップに要る事実は Step5 の本文に反映済み。

## 計画との差分

- **knip の版**: Step1 で試した 6.56.2 は公開（2026-12-16 09:26 UTC）から 1 日未満で、`pnpm add` が `pnpm-workspace.yaml` に `minimumReleaseAgeExclude`（knip と依存 50 件ほど）を書き込んだ。除外を足すより、公開から 4 日経った 6.56.0 に固定した。`pnpm-workspace.yaml` は変わらない。`pnpm-lock.yaml` では knip の依存のほか、`yaml` が 2.9.0 → 2.9.1 に上がった。
- **設定を 2 つに分けた**: ワークスペースモード用の `ts-config/knip.json` はルート `"."` の `entry`・`project` を空にしている。これを `-D` のパッケージにそのまま渡すと、そのパッケージ自身がルート扱いになって何も解析されない。workspace 外用に `ignore` だけの `ts-config/knip-package.json` を足した。
- **workspace 外のパッケージの選び方**: 追跡されている `package.json` のうち、ルート・`pnpm-workspace.yaml` のメンバー・`targets.EXCLUDE_PATTERNS` に当たるもの・`agent-compat/formats/*`（Cline プラグインの書式サンプル）を除いたもの。今は `mcps/dynamic_prompt/admin-web` だけ。
- **未インストールのパッケージ**: 飛ばさずに解析し、`node_modules` が要る種類（dependencies・devDependencies・optionalPeerDependencies・unlisted・binaries）の指摘だけ落として stderr に出す。admin-web で出ていた `next` の binaries の誤検知がこれで消え、export・type の指摘は残る。
- **カテゴリの割り当て**: 未使用ファイル・export・type・メンバー・依存は `unused`、unlisted・binaries・unresolved は `dependency`、duplicates は `simplification`。知らない種類は種類名をルール名にして `lint`。
- **aim2 の providers**: `tools/llm/aim2/src/providers/*` の export には message に「may be loaded by name at run time; check before removing」を付けた。Step5 のレポートで「要確認」にする。

## 実測（2026-12-17、WSL2）

- knip: 96 件、3.2 秒（workspace 1 回＋admin-web 1 回）。exports 71・types 12・devDependencies 2（pwq・pwdo の `tsx`）が workspace、admin-web が exports 6・types 5。unused files は 0。
- Step1 の「exports 33」は指摘のあるファイル数で、件数では 71。exports の大半は、モジュール内でしか使わない定数・関数に `export` が付いているもの（テストからも使われていない）。
- `just analyze` 全体: 約 18 秒。

## 完了記録

- 完了範囲: knip の collector（`collectors/knip.py`）、設定 2 つ（`ts-config/`）、テスト 5 本（`tests/test_analysis_collectors_knip.py`、knip の出力をフィクスチャで与える）、ルート `package.json`・`pnpm-lock.yaml` への knip 6.56.0 の追加、`maintenance/scripts/AGENTS.md` の追記。
- 検証: `uv run pytest tests`（maintenance/scripts）172 passed, 1 skipped。`ruff check`／`ruff format --check`、解析用プロファイルでの自己検査は指摘なし。`just analyze` で 6 collector すべて成功。
- 未確認: Windows の PowerShell からの `pnpm exec knip`（WSL でだけ実行した。呼び方は jscpd と同じ `shutil.which("pnpm")` 経由のリスト引数）。
- 計画との差分: 上記「計画との差分」のとおり（版、設定の分割、未インストール時の扱い）。
