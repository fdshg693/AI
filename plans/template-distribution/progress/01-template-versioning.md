# Step 1 の検証結果（2026-12-23）

- `check_template_versions.py`（11 件）・`check_readmes.py`・`check_starters.py`（3 件）: エラー 0。
- `core/tests`: 25 件成功（`uv run --no-project --python 3.13`、CI と同じ呼び方）。
- templates の実際の pre-commit（decisions のガイドで確認し、変更は戻した）:
  - ガイドを変えて版を上げない → 失敗し、直し方が出る。
  - 版と CHANGELOG を上げる → 成功。
  - ガイドを消すだけ → 失敗。
- `maintenance/scripts/tests/real_hooks.py`: 全 29 ケース成功。
- スキルの `scaffold_template.py` で作った雛形: 宣言の検査を通り、`CHANGELOG.md` は到達不能に数えられない。

## 今回の変更と関係しない既存の問題

- `core/idea-exploration/tests` は Windows で 4 件エラーになる。`subprocess.run(text=True)` に `encoding` が無く、UTF-8 の出力を cp932 で読むため。`PYTHONUTF8=1` なら全件通る。
