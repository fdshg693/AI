# Step3 Linux で落ちるテストの修正: 実装メモ（2026-12-04、WSL2 Ubuntu 24.04）

> [../03-linux-test-fixes.md](../03-linux-test-fixes.md) の実行記録。

## コミット

`tools` サブモジュール（ブランチ `wsl`）。版数は pre-commit の自動 patch バンプ任せ。

| #    | コミット  | 件名                                                                  |
| ---- | --------- | --------------------------------------------------------------------- |
| 1    | `616e3d6` | fix(tools): let icw tests collect on Linux without winpty             |
| 2    | `4fd7a1b` | fix(tools): make icw --version work without winpty                    |
| 3    | `27c46c3` | fix(tools): stop aim from reading models.json at import time          |
| 4・5 | `89ed515` | test(tools): derive skill-tools test paths from the product resolvers |
| 6    | `5076ecf` | test(tools): pin host tags in the pyinspect import-wheel test         |
| 7    | `303eaee` | test(tools): isolate the vscode-profiles backup cache on every OS     |

ルール追記（`maintenance/docs/tool-conventions.md`「テストの OS 依存」）とポインタ更新はアンブレラのコミット。

## 計画との差分

### 1: `test_screen.py` も収集エラーだった

計画の 2 ファイルを直すと、収集が止まらなくなって `test_screen.py`（プロセスを起動しない OS 非依存のテスト）も `winpty` で落ちることが分かった。`icw_core/__init__.py` が `icw_core.session`（モジュール先頭で `from winpty import PtyProcess`）を即時 import していたため、`icw_core.screen` だけを読みたくても `winpty` が要る。`__init__` の `InteractiveSession`/`ReadyResult` を `__getattr__` による遅延 import にした（公開 API は同じ）。

2 つの Windows 専用テストは `importorskip("winpty")` ではなく、import より前に `if sys.platform != "win32": pytest.skip(..., allow_module_level=True)` を置いた。`importorskip` だと Windows で `pywinpty` が入っていないときにも黙ってスキップになり、Windows での挙動が変わるため。

### 2: テスト側のリストではなく製品コードで直した

計画は「Windows 専用ツールのリストをテスト側に持ってスキップ」だったが、`icw_cli.py` が `icw_core.session` から使っていたのは定数 `DEFAULT_DIMENSIONS` だけだった。定数を `icw_core/screen.py` に移し（`session.py` はそこから import し直す）、Linux でも `icw --version` が動くようにした。tool-conventions の `--version` 契約（設定・副作用なしで答える）を全 OS で満たし、テストに OS 判定を足さずに済む。README のカスタマイズ表も更新した。

### 3: aim の遅延読み込みの形

- `MODELS_CONFIG`／`MODELS`／`DEFAULT_MODEL` はモジュール属性として残し、既存の `__getattr__`（pricing の遅延 export）に足した。CLI 内部は `models_config()`／`model_ids()` を呼ぶ（関数内の裸の名前はモジュールの `__getattr__` を通らないため）
- `MODELS` の dict はキャッシュして CLI 内部と同じものを返す。`tests/test_pricing.py` が `monkeypatch.setitem(MODELS, ...)` で書き換えた略記を CLI に使わせているため（毎回新しい dict を返す最初の実装で 1 件落ちた）
- `build_parser()` が `--model` の `choices`/`default` のために設定を読むので、`main()` 冒頭で `sys.argv[1:] == ["--version"]` を早期分岐（tool-conventions の「実装の目安」の型）
- `models.json` が無いときは `models.json.example` のコピーを案内して終了コード 1
- テストは `tests/conftest.py` で `aim_cli.MODELS_PATH` を `models.json.example` に差し替える。`test_committed_models_json_loads` は `test_committed_models_json_example_loads` に改名し、設定が無いときの `--version`・エラーのテストを 2 件足した
- `models.json` を一時退避して、テスト 95 件・`aim --version`・`test_registered_cli_versions.py -k aim` が通ることを確認した
- aim2（Node）も同じ `models.json` を持つが、退避しても `aim2 --version` は動いた。対応不要

### 5: 同じ前提のテストがもう 1 つあった

`tools/skill-tools/tests/test_all_projects.py::test_global_scope_comes_last` も `tmp_path / "appdata" / ...` にグローバル設定を置いていた（Linux では読まれないが、見出しの検査だけなので通っていた）。同じく `user_config_path()` に直した。skill-tools の autouse fixture `isolated_user_config` は既に全 OS の設定先を隔離しているので、実ホームへの書き込みは無い。

### 7: macOS も隔離

`user_cache_dir()` の macOS 分岐は環境変数ではなく `Path.home()` を使うので、autouse fixture で `HOME`／`USERPROFILE` も `tmp_path` に向けた。テストの `cache = tmp_path / "cache"` は `cache = user_cache_dir()` にし、各テストの `LOCALAPPDATA` 差し替え（7 か所）は消した。修正後に全テストを走らせても `~/.cache/vscode-profiles/backups/` のフォルダ数は 13 のまま増えなかった。

## 横断 grep

`rg -n "APPDATA|LOCALAPPDATA" tools/*/tests tools/*/*/tests workflow/*/tests agent-compat --glob '*.py'`: skill-tools・vscode-profiles 以外の tools のテストに隔離漏れは無い。agent-compat の通知（`LOCALAPPDATA` の状態ディレクトリ）は Step5 の範囲。

## 完了記録

- **完了範囲**: 表の 1〜7 をすべて修正し、ルール（tool-conventions「テストの OS 依存」）を追記した
- **検証結果**: workspace 全メンバーで pytest を再実行し失敗なし（aim 95、icw 3+2 skip、skill-tools 623+4 skip、pyinspect 46、vscode-profiles 80+1 skip、agent-tooling 414、wrapper 342、automation 185、dynamic_prompt 201、memo 183、maintenance/scripts 125 ほか）。Windows・macOS での実行は WSL からは未確認
- **計画との差分**: 上記 1・2・3・5・7。プラン本文の「実行中に判明した変更」に要約を反映済み
