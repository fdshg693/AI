---
type: Plan Step
status: planning-research
---

# Step 6: Linux での再発を CI で防ぐ（要ユーザー判断）

> [00-overview.md](00-overview.md) の続き。Step3・Step5 の完了後に着手する（先に入れると赤いまま。05 は既存テストを変える）。

## やること

CI は Ubuntu で動いているが、アンブレラの `.github/workflows/umbrella-check.yml` が回すのは `maintenance/scripts` のテストの一部（`test_skills_plugin_index*`、`test_check_local_configs.py`、`test_repo_git.py`）だけで、workspace メンバーの pytest は回していない。`tools` サブモジュールの CI は `tool-release.yml` だけ。そのため Linux でだけ落ちるテストが見つからずに溜まった。workspace メンバーの pytest を Linux で回す CI を足すかどうか、どこに置くかをユーザーと決めて入れる。

## 調査観点

- 置き場所の候補: (a) アンブレラの `umbrella-check.yml` にジョブを追加（サブモジュールを checkout する必要あり）、(b) `tools`・`agent-compat` 各サブモジュールに PR 時のテスト workflow を新設、(c) 入れない（Step3 の修正と規約追記だけにする）
- 実行時間と費用: プラン作成時の手元実行で、`tools/skill-tools` が約 36 秒、他は数秒。全メンバーで数分の見込み。Actions の分数への影響
- ネットワーク・秘密情報が要るテスト（`tools/llm/*`、`web-research/*`）がオフラインで通るか、スキップ印があるか
- Python の版: `.python-version` に合わせる（03 の 6 は 3.13 でしか落ちない）。`umbrella-check.yml` は既に `submodules: recursive` で checkout しているので、ジョブ追加は容易
- Windows 専用テスト（icw）が Linux で正しくスキップされること（Step3 の 1・2）
- `.github/workflows/` のジョブは OWNER/COLLABORATOR だけが起動できる設定との関係（`CONTRIBUTING.md`）

## 調査結果

（実行時に記入。採った案と理由。案が決まったら、このファイルに「触るファイル」「決定事項」「ルール更新ポイント」を足して実装ステップとして進める）

## 進め方

- **実行主体**: メインエージェント。置き場所の (a)〜(c) は AskUserQuestion でユーザーに選んでもらう。
- **TODO化**: 調査とユーザー確認で 1 TODO、workflow 追加と初回の緑確認で 1 TODO。
