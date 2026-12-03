---
type: Rough Plan
status: drafting
---

# skill-tools: フォルダが無い管理エントリを remove-skills で外せない ラフプラン

## 何が起きたか

別リポジトリ（concepts）で、skill-tools で入れたスキル `writing-mermaid-diagrams` を自作スキルに改造するため `git mv .claude/skills/writing-mermaid-diagrams .claude/skills/diagram` で改名した。その後に manifest からエントリだけ外そうとしたところ、失敗した。

```text
$ skill-tools remove-skills --dry-run writing-mermaid-diagrams
skill-tools: managed installation is missing: <project>/.claude/skills/writing-mermaid-diagrams
$ skill-tools remove-skills --dry-run --force writing-mermaid-diagrams
（同じエラー、exit 4）
```

回避策として、`.skill-tools/manifest.json` から該当エントリを手で消した。

## 原因（コードを読んだ範囲）

- `tools/skill-tools/skill_tools/install/installer.py` の `execute_remove_locked` が、エントリごとに `verify_managed_entry(root, entry, force=force)` を呼ぶ。
- copy モードでは `install/manifest.py` の `verify_entry` が `if not target.is_dir(): raise InstallError("managed installation is missing: ...")` を出す。この判定は `force` の影響を受けない（`force` で飛ばすのはファイルごとのハッシュ検査だけ）。
- link モード（`verify_link_entry`）でも同じ問題があるかは未確認。

## 直し方の案

- **案A**: remove のとき、インストール先が無ければ「削除するものが無い」として manifest からエントリを外すだけにする。dry-run では `would forget (directory missing)` のように表示する。
  - フォルダが無いのに管理を続ける意味は無いので、`--force` 無しで外してもよさそう？　ユーザーが知らずに消していた場合を考えると、警告は出したい。
- **案B**: `--force` のときだけ、フォルダが無いエントリを manifest から外す。既定の挙動は今のまま（エラー）。
  - 安全側だが、エラーメッセージで `--force` を案内しないと気づけない。
- **案C**: 専用のサブコマンド（`forget-skills` / `remove-skills --keep-files`）を足す。「管理から外すがファイルは残す」も同じ仕組みで扱える。
  - 今回の本当の用途は「改造するので管理から外したい（フォルダは消したくない）」。これを改名前にやれれば、そもそもエラーにならない。案A/Bは「改名した後」の救済、案Cは「改名する前」の正しい手順を用意する話で、両方あってもよい。

## 気になっている点・迷っている点

- `update-skills` / `sync-skills` もフォルダが無いエントリで同じエラーになるはず。どこまで同じ扱いにするか。
- 改名先（`.claude/skills/diagram`）を manifest が追えないのは仕方ない。追う必要もなさそう。
- link モードで store 側の参照カウント（`store.remove_referrers`）が残らないか。案Aで manifest だけ消すと store の参照が残るかもしれない。
- テストはどこにあるか、既存の remove のテストに「フォルダが無い」ケースを足せるか。

## 次にやること

1. link モードでも再現するかを確かめる（`verify_link_entry` を読む）。
2. `update-skills`・`sync-skills` の同じケースの挙動を確かめる。
3. 案A〜Cのどれにするか決めて（Cは A/B と併用もあり）、詳細プランに整理する。
