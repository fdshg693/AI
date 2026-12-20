# Step 3 実装メモ

> [../03-stage-catalog-md.md](../03-stage-catalog-md.md) の実行記録。後続への作業指示は各ステップのプラン本文が正本。

## 検証（2026-12-20）

- Windows のハーネス: 全 29 ケース（既存 27 ＋ 追加 2）が `all ok`。残る注記は 04 の `local-configs-check` だけ
- WSL: `test_precommit_boundary.py`・`test_precommit_main.py`・`test_repo_git.py`・`test_sync_uv_lock.py` の 55 件が通過
- Windows の pytest: `maintenance/scripts/tests` で落ちるのは、02 と同じ 4 ファイル（境界テスト・`test_build_skill_tools_help.py`・`test_skills_plugin_index.py`・`test_skills_plugin_index_hook.py`）だけ。後の 3 ファイルは WSL では全件通過
- フックの外の `just skills-catalog-md` は、コミット済みの `CATALOG.md` と同じ内容を出す（差分なし）
- 未確認: macOS。`index.lock` の競合は単体テストで模擬しただけ（`catalog_with_parallel_generate` は並列に流すが、衝突したかどうかは見ていない）

## 実装中の判断

- 今までの生成は作業ツリーを丸ごと読んでいた。ステージしない間は害が無かったが、自動でステージすると、コミットしていないスキルの変更が `tools`・`agent-compat`・`workflow` のコミットに黙って入る（`skills` は skills plugin index の検査が止める）。そこでフックの中では index から読む
- ステージ済みの SKILL.md だけは作業ツリーから読む。fix の補完（`meta.version` など）は作業ツリーに書かれ、index に入るのは fix ジョブが終わった後のため。未ステージの部分は lefthook が先に退避している
- git の呼び出しは、プラグインごとではなくコミット元ごとにまとめた（Windows ではプロセスの起動が遅い）
- `sync()` も書く直前に手の変更を確かめる。preflight は補完の前に走るので、補完で初めて `CATALOG.md` が古くなる場合を見落とすため
