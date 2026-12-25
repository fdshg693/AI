---
type: Rough Plan
status: drafting
---

# skill-tools の GitHub source を未認証でも使えるようにする ラフプラン

## 何が起きているか

`source.type: github` では、`GITHUB_TOKEN` が無いとスキルもテンプレートも 1 件も導入できない。GitHub API の未認証の上限は 1 時間に 60 回で、1 回の導入がそれを超える。2026-12-26 に skill-tools 0.31.3 で、空のプロジェクトに対して数えた。

| コマンド                      | リクエスト数 | 内訳                        | 時間（トークンあり） |
| ----------------------------- | ------------ | --------------------------- | -------------------- |
| `skills install task-tracker` | 164          | commit 1・tree 10・blob 153 | 69 秒                |
| `templates install plans`     | 196          | commit 1・tree 10・blob 185 | 83 秒                |
| `hooks list`                  | 14           | commit 1・tree 10・blob 3   | 7 秒                 |

- トークン無しで `skills install task-tracker` を実行すると、403（`rate limit exhausted`）で終了コード 3 になる。何も書き込まれない。
- トークンがあれば正しく動くが、1 分以上かかる。

## 原因

- `discover_catalog` が、名前を解決するために全スキルの `SKILL.md`（140 件）を読む。
- `GitHubSource`（`tools/skill-tools/skill_tools/source/__init__.py`）は、1 ファイルを 1 回の blob API で読む。キャッシュは 1 回の実行の中だけ。
- tree は、アンブレラと 9 つのサブモジュールで計 10 回かかる。

## 案（どれにするかは未定）

- **A. リポジトリごとの書庫（tarball）をまとめて取る**: 回数はリポジトリの数で決まり、時間も縮む見込み。書庫の大きさと、使わないサブモジュールを省けるかを先に測る。
- **B. ファイルを `raw.githubusercontent.com` から commit 指定で読む**: 変更は小さい。API の上限とは別枠のはずだが、別の制限があるかを公式文書で確かめる。140 件を順に取るので、並列にしないと遅いまま。
- **C. blob を sha ごとに端末へキャッシュする**: 2 回目から速い。初回は上限を超えるので、単独では解決しない。
- **D. トークンを必須と明記する**: README と導入手順に書き、最初のリクエストの前に警告する。直さない場合の最低限。

## 次にやること

1. A の書庫の大きさと、B の制限を調べて、案を選ぶ。
2. 目標を決める。例: トークン無しで `skills install` と `templates install` が続けて数回できる。
3. [plan-writing.md](../../guides/plan-writing.md) のフォーマットで詳細プランにする。
