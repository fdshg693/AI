---
type: Rough Plan
status: promoted
---

# スキルの allowed-tools を PowerShell からの起動にも効かせる ラフプラン

## 何がしたいか（ざっくり）

スキルの `allowed-tools` に `Bash(...)` しか書いていないと、Windows の Claude Code が PowerShell ツールからコマンドを起動したとき、事前許可の対象にならない（はず）。スキルが案内するコマンドは、どちらのシェルから起動しても確認なしで動くようにしたい。

## 分かっていること

- 2026-12-23、Windows。別プロセスの `claude -p` で httpx の実装を尋ねたところ、`inspecting-python-libraries` が選ばれ、`pyinspect` は PowerShell ツールから起動された。スキルの `allowed-tools` は `Bash(pyinspect *)` だけ。試したのは 1 回。
- このときは permission mode が `auto` で、起動は拒否されなかった。確認を求めるモードで実際に止まるかは見ていない。
- 同じ書き方はこのスキルだけではない。`allowed-tools` に `Bash(...)` を書いた `SKILL.md` は 43 件あり、`PowerShell` を書いたものは 0 件（サブモジュールを含む）。
- PowerShell ツールは、Windows では既定で有効。Git Bash 導入済みの場合は claude.ai・Console アカウントだけ（`writing-skill/skills-reference.md`）。macOS・Linux・WSL では環境変数で有効にしない限り出ないので、主に Windows の問題。
- `skill-tools feedback list inspecting-python-libraries` に、同じ指摘が `open` で残っている。

## 気になっている点・迷っている点

- そもそも困るのか。確認が 1 回出るだけなら、直す価値は小さいかもしれない。`dontAsk` や `claude -p` では拒否になり、スキルが動かない可能性がある。先に再現を見て決める。
- `PowerShell(pyinspect *)` という書き方が `allowed-tools` で使えるか。手元の資料では確かめられていない。公式ドキュメントの権限ルールの節を見る。
- PowerShell では `;` でつないだ複数のコマンドを 1 回で起動していた。つないだコマンドの全部にルールが当たるのか。
- 直す範囲:
  - 案 A: `inspecting-python-libraries` だけ直す。小さいが、残り 42 件は同じまま。
  - 案 B: 43 件すべてに `PowerShell(...)` を足す。漏れは無くなるが、全件の `meta.version` が上がる。`${CLAUDE_SKILL_DIR}` を含むパターンや `mkdir -p` のような Bash 前提のコマンドは、機械的に置き換えられない。
  - 案 C: 本文で「Bash ツールで実行する」と指示する。許可は広げずに済むが、守られる保証は無く、Git Bash の無い端末では動かない。
  - 今の感触は、A で効くことを確かめてから、PowerShell で起動されやすいもの（単体の CLI を呼ぶスキル）へ広げる。
- `Bash(git *)`・`Bash(gh *)`・`Bash(uv run *)` のような広い許可も、そのまま PowerShell に広げてよいか。許可を増やす変更なので、1 件ずつ見たほうがよさそう。
- 今後のスキルのために、`writing-skill` に書き方を足すか、`allowed-tools` の検査を作るか。範囲が決まってから考える。

## 次にやること

1. 公式ドキュメントで、PowerShell の権限ルールの書式と、`allowed-tools` での扱いを調べる。
2. Windows で、`inspecting-python-libraries` を使う `claude -p` を `dontAsk` で起動し、`PowerShell(pyinspect *)` の有無で結果が変わるかを比べる。`--allowedTools` に `pyinspect` を入れると差が見えないので、入れない。どちらのシェルを使うかは毎回同じとは限らないので、PowerShell を使うよう頼み、何回か試す。
3. 結果で範囲（A〜C、または何もしない）を決め、[plan-writing.md](../../guides/plan-writing.md) のフォーマットで詳細プランに整理する。何もしないなら、理由を書いて `abandoned` にする。
