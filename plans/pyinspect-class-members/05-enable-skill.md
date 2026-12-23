---
type: Plan Step
status: implementing-done
---

# Step 5: このリポジトリで使うスキルの対象に入れる

## やること

`inspecting-python-libraries` を `install_skills` に足して `.claude/skills/` に入れ、実際の調査で使えることを確かめる。

## 読むべきファイル・実行推奨Grep

- 優先度 高: `skill-tools.example.yaml` の `install_skills` と、冒頭の説明 — 書き方と、`sync`・`update` の違い
- 優先度 中: `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` — `sync`・`doctor`・`feedback add` の使い方

## 触るファイル

### 変更

- `skill-tools.example.yaml` — `tools/_plugin/my-tools/skills/inspecting-python-libraries/SKILL.md` を足す（コミットする）
- `skill-tools.yaml` — 同じ行を足す（この端末だけ。gitignore 済み）

`.claude/skills/` の中身は `sync` が作る。手で置かない。

## 決定事項・注意点／落とし穴

- Step 4 のコミットの後に行う。`sync` は入っているスキルを更新しないので、先に入れると古い内容が残る。後からスキルを直したときは `skill-tools skills update` を使う。
- `sync` は、一覧に無い管理下のスキルを消す。先に `--dry-run` で、追加が 1 件だけで削除が無いことを確かめる。
- `skill-tools.yaml` を example で上書きしない。端末ごとの違いを消さないよう、1 行だけ足す。
- 入れるのはこのスキルだけ。スキルが案内する `use-context`・`grep-app` は、このリポジトリには入っていない。同じ用途は導入済みの `web-lookup`（Context7・grep.app を含む）で足りるので、足さない。
- `pyinspect` コマンドはこの端末には導入済み。ほかの端末では `uv tool install --editable tools/pyinspect` と、`skill-tools.yaml` への追記、`sync` が要る。
- `meta.status` は `experimental` のままにする。実際の調査で使ってから見直す。

## ルール更新ポイント

- 無し。一覧の正本は `skill-tools.example.yaml` で、`README.md` はそこを指している。

## 進め方

- **実行主体**: メイン。使えることの確認は、メインがリポジトリルートで `claude -p` を別プロセスとして起動して行う（今のセッションの文脈を持ち込まないため）。
- **TODO化**: 「対象への追加と導入」「使えることの確認」の 2 つ。コミットはアンブレラで 1 つ。
- **完了条件**:
  - `skill-tools skills installed` に載り、`skill-tools doctor` にこのスキルの問題が出ない。
  - 別プロセスのセッションで、スキル名を出さずに配布物の実装を尋ね、このスキルが選ばれて `pyinspect` が動く。
  - 気づいた点は `skill-tools feedback add` で残す。最後のステップなので、`progress/` に完了記録を書く。
