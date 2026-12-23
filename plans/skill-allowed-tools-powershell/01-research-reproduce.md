---
type: Plan Step
status: implementing-done
---

# Step 1: 再現と、効く書き方の確認

> [00-overview.md](00-overview.md) の続き。このステップではリポジトリのスキルを変えない。

## やること

最小の試験用プラグインを scratchpad に作り、Windows の `claude -p --permission-mode dontAsk` で PowerShell ツールからコマンドを起動させて、`allowed-tools` の書き方による違いを比べる。結果を下の「調査結果」に書き、Step 2・3 の範囲を確定する。

## 調査観点

試験用スキルは条件ごとに 1 つ作り、`allowed-tools` 以外を同じにする。本文では「PowerShell ツールで、このコマンドをそのまま実行する」と指示する。

| #   | `allowed-tools`                                 | 実行させるコマンド（シェル）                                 | 知りたいこと                                       |
| --- | ----------------------------------------------- | ------------------------------------------------------------ | -------------------------------------------------- |
| 0   | なし                                            | `pyinspect --help` と `pyinspect <name>==<版>`（PowerShell） | 対照。許可が無くても通るコマンドではないか         |
| A   | `Bash(pyinspect *)`                             | 0 と同じ（PowerShell）                                       | 拒否されるか（問題の再現）                         |
| A'  | `Bash(pyinspect *)`                             | 0 と同じ（Bash）                                             | 対照。試験環境でスキルの許可が効いているか         |
| B   | `Bash(pyinspect *) PowerShell(pyinspect *)`     | 0 と同じ（PowerShell）                                       | 許可されるか                                       |
| C1  | B と同じ                                        | `;` でつないだ `pyinspect` 2 つ（PowerShell）                | つないだコマンドがすべて許可されるか               |
| C2  | B と同じ                                        | `pyinspect` の出力を `Select-Object` へ渡す（PowerShell）    | 許可に無いコマンドレットが混ざると止まるか         |
| D   | `PowerShell(python ${CLAUDE_SKILL_DIR}/*.py *)` | `python ${CLAUDE_SKILL_DIR}/x.py arg`（PowerShell）          | `PowerShell(...)` の中でも変数が置き換わるか       |
| D'  | D の変数を実際の絶対パスで直書きしたもの        | D と同じ（PowerShell）                                       | 対照。D の拒否が、置換とパスの照合のどちらによるか |
| E   | `Bash(python ${CLAUDE_SKILL_DIR}/*.py *)`       | D と同じ（Bash）                                             | 対照。今の `Bash(...)` は効いているか              |

- D・D'・E は、本文のパスを引用符で囲む形と囲まない形の両方を試す。実際のスキルは、ルールが引用符なしで本文が引用符付きのものが多い。`uv run` の形も 1 つ試す。
- 最初に `init` イベントのツール一覧に `PowerShell` があることを確かめる。無ければ試験を中止し、原因を調べる。
- 各条件 3 回。`Skill` ツールで試験用スキルが起動し、指定したシェルが使われた回だけを数える。やり直しは条件ごとに 3 回まで。
- 判定には、最終回答ではなく `stream-json` の `tool_use` のツール名・コマンドと、`result` の `permission_denials` を使う。
- A で拒否された後、Claude が Bash に切り替えて成功したかも記録する。実害の大きさの材料になる。

### 試験の条件で守ること

- **`run_dogfood.py` は使わない**。拒否リストに `Bash(git push:*)` などがあり、Git Bash のある Windows では、`Bash` の拒否ルールが 1 つでもあると PowerShell ツールごと無効になる。`CLAUDE_CODE_USE_POWERSHELL_TOOL=1` で戻せるが、今度は拒否リストが PowerShell に効かない。
- 起動の引数は `run_dogfood.py` の `build_command` にならう（`--setting-sources ""`・`--strict-mcp-config`・`--no-session-persistence`・`--max-budget-usd`）。`--disallowedTools` は付けず、`--allowedTools` は `Skill` だけにする。`pyinspect` や `PowerShell` を入れると差が見えない。
- 環境変数 `SKILL_TOOLS_TELEMETRY_DISABLE=1` を付ける。
- 実行させるのは読み取りだけのコマンドにする。拒否リストの代わりになるものが無いため。
- モデルは `haiku`。指示どおりに PowerShell を使わないときだけ `sonnet` に上げる。

## 調査結果

### 公式ドキュメントで分かったこと（2026-12-23）

手元のスナップショット `skills/plugins/cc-knowledge/skills/claude-code-docs/output/llms-full.txt` で確認した。

- `PowerShell(git commit *)` の形のルールがあり、書き方は `Bash` と同じ。大文字と小文字は区別しない。— https://code.claude.com/docs/en/permissions#powershell
- `;`・`|`（PowerShell 7 以降は `&&`・`||` も）でつないだコマンドは 1 つずつ照合され、すべて許可されていないと確認が出る。`allowed-tools` に無いコマンドが混ざると止まる見込み。— 同上
- `Bash` のルールは PowerShell ツールを制限しない。`Bash` の拒否ルールがあると PowerShell ツールが無効になる。— https://code.claude.com/docs/en/tools-reference#bash-deny-rules-also-turn-off-the-powershell-tool
- PowerShell ツールが有効な Windows では、Claude は PowerShell を主なシェルとして扱う。スキルのコマンドが PowerShell から起動されるのは例外ではない。— https://code.claude.com/docs/en/tools-reference#enable-the-powershell-tool
- `${CLAUDE_SKILL_DIR}` が置き換わる場所は「本文」と「`allowed-tools` の **Bash** ルール」とだけ書かれている。`PowerShell(...)` で置き換わるかは書かれていないので、条件 D で確かめる。— https://code.claude.com/docs/en/skills#available-string-substitutions
- auto モードは、`Bash(python *)` のようなインタプリタのワイルドカード許可を無視し、分類器に回す。Step 3 の対象の多くは、auto モードでは足しても差が出ない可能性がある。— https://code.claude.com/docs/en/settings-reference

### 実機の結果

2026-12-23、Claude Code 2.1.354、`haiku`。各条件 3 回で、すべて 3 回とも同じ結果だった。条件ごとの表は [progress/01-research-results.md](progress/01-research-results.md)。

- **問題は再現した**。0 と A は拒否、A' と B は許可。`Bash(...)` は PowerShell に効かず、`PowerShell(...)` を並べると通る。A で拒否された後に Bash へ切り替えた回は無く、作業はそこで止まった。
- **`${CLAUDE_SKILL_DIR}` は `PowerShell(...)` の中でも置き換わる**（D は D' と同じ結果）。`uv run` でも同じ。
- **パスの引用符の有無がルールと本文で違うと拒否される**。`Bash(...)`（E）でも同じで、両方を囲むか、両方を囲まなければ通る。
- **つないだコマンド**は、許可したコマンドどうしなら通る（C1）。`Select-Object` へのパイプも、許可に無くても通る（C2）。許可に無い `python -c` を `;` でつなぐと全体が拒否される。

進み方: Step 2 へ進む。E は引用符付きの本文でだけ拒否されたので、直し方をユーザーに確認し、ルール側を囲んで本文に合わせると決めた（2026-12-23）。

### 結果ごとの進み方

| 結果                          | 進み方                                                                                                                                                                             |
| ----------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A' が拒否される               | 試験環境の問題。試験を直してやり直す                                                                                                                                               |
| 0 と A が許可される           | そのコマンドは許可が無くても通る。許可が要る別のコマンドで試し直し、それでも A が拒否されなければ Step 2・3 を行わない。理由を完了記録に書き、フィードバックを解決済みにして終える |
| 0 は拒否、A は許可            | `Bash(...)` が PowerShell にも効いている。Step 2・3 を行わず、同じように終える                                                                                                     |
| A は拒否、A' は許可、B も拒否 | 書き方が効かない。Step 2・3 を止め、ユーザーと相談する                                                                                                                             |
| A は拒否、B は許可            | Step 2 へ進む                                                                                                                                                                      |
| D は許可                      | 許可された引用符の形に合うスキルを Step 3 で直す                                                                                                                                   |
| D は拒否、D' は許可           | 変数が置き換わらない。Step 3 から `${CLAUDE_SKILL_DIR}` を含むルールを外し、`writing-skill` に制限として書く                                                                       |
| D・D' は拒否、E は許可        | PowerShell でのパスの照合が違う。照合される形を探し、見つからなければ上と同じ扱いにする                                                                                            |
| E も拒否                      | 今の `Bash(...)` も効いていない。別の不具合として記録し、Step 3 の前にユーザーと相談する                                                                                           |
| C1 か C2 が拒否               | スキルは変えない。`Select-Object` などへの許可は足さず、制限として `writing-skill` に書く                                                                                          |

## 進め方

- **実行主体**: メインエージェントが Windows 端末で行う。WSL では PowerShell ツールが既定で出ないので再現しない。
- **TODO化**: ステップ全体を 1 項目。結果を本ファイルに書き、Step 2・3 の範囲を直してから完了にする。生の `stream-json` はコミットしない。
