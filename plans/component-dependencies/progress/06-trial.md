# Step 6: 同梱の試用結果

2026-12-24、Windows、skill-tools 0.30.0（local source）。空の git リポジトリに導入した。

| 導入              | 入ったスキル        | 確かめたこと                                                                                                               |
| ----------------- | ------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `plans`           | `review`            | `lint_plans.py` がエラー 0。Claude Code（Haiku）から `review` を呼び、未コミットの `calc.py` の不具合が報告された          |
| `plans --no-deps` | なし                | `lint_plans.py` がエラー 0。`status` は `bundle-missing` を出すが、終了コードは 0                                          |
| `threads`         | `review`            | `includes` の `plans` の分が入る                                                                                           |
| `oss-notes`       | `learning-codebase` | `lint_oss_notes.py` がエラー 0。スキルでの対話は試していない                                                               |
| `spoken-script`   | `azspeech-cli`      | 記入例を検証・抽出し、手順 6 のとおりに変換した YAML が `azspeech dialogue --dry-run` を通った。キーが無く合成はしていない |

- `review` は出力を `temp/review/` に書く。導入先で `temp/` を無視していないと未追跡として残るので、`plans` の README とガイドに書いた。

## `gh-pr` を `oss-notes` から外した理由

- `SKILL.md` が読み込み時に `gh repo view` を実行する。GitHub の remote が無いリポジトリでは失敗し、スキル自体が読み込めない（試して確認）。
- remote があっても、表示されるのは開いているメモ用リポジトリのブランチと PR で、対象の OSS のものではない。`oss-notes` は clone とメモを別のリポジトリに置く前提。
- `pr-create.py` は `gh pr create --head <branch>` を呼ぶ。fork から出すときに要る `<user>:<branch>` の形にしない（コードと `gh pr create --help` を読んで判断。実際の fork では試していない）。
