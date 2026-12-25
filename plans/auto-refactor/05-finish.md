---
type: Plan Step
---

# Step 05: 手順・スキル・規約を整えて完成させる

Step 07 の後に行う（番号は実行順を表さない）。

## やること

- 「直したい場所を決める → 指定して回す → 監査する → 取り込む → 見送り・破棄を引き継ぐ → 片付ける」を、初めて使うエージェントが文書だけで行えるようにする。途中経過の確認と再開も含める。
- どんなときに使い、どんなときに使わないかを、Step 07 の結果に基づいて書く。
- 設計判断・ゲートの基準・測った品質・限界を文書に残す。
- 既存の手順との矛盾を解消する。
- 文脈を持たないエージェントに、文書だけで小さなキャンペーン（2 サイクル、約 $2）を最後まで行わせ、詰まった箇所を直す。費用は先にユーザーに伝える。

## 読むべきファイル

- `maintenance/docs/AGENTS.md`・`maintenance/docs/skill-improving-meta-skills.md` — 文書の書式と、置き場所の決め方
- `maintenance/plugin/skills/finding-refactor-targets/SKILL.md`・`maintenance/plugin/skills/changing-skills-and-tools/SKILL.md`
- `plans/auto-refactor/progress/` — 実測値と、実際に詰まった点

## 触るファイル

- `maintenance/auto-refactor/README.md`（変更） — 入口。「試用中」の説明を実態に合わせる
- `maintenance/auto-refactor/AGENTS.md`（変更） — 設計の理由のリンク先を、プランから `maintenance/docs/auto-refactor.md` に変える
- `README.md`（変更） — `maintenance/` の中身の一覧
- `maintenance/docs/auto-refactor.md`（新規）・`maintenance/docs/index.md`（再生成）
- `maintenance/docs/static-analysis.md`・`maintenance/docs/repo-layout.md`（変更）
- `maintenance/plugin/skills/running-auto-refactor/SKILL.md`（新規）
- `maintenance/plugin/skills/finding-refactor-targets/SKILL.md`・`maintenance/plugin/README.md`・`maintenance/README.md`（変更）
- `plans/auto-refactor/progress/`（変更） — 完了記録

## 決定事項・注意点

- 主な使い方は対象の指定。全体から選ぶ使い方も残すが、`round4` で採用率と費用が悪化した実測を添える。
- 使いどころは、[Step 07 の結果](progress/07-targeted-trial.md)から次のように書く。
  - 問題の説明文での指定は、狙った問題だけを 1 回で直せた（採用 1/1、$1.01）。直した後に満たしたいことまで書くと、監査で 1 つずつ確かめられる。
  - 関数の指定は、`795a3cc` で仕様に上限を伝えるようにしてから 2/2 で採用（計 $1.50）。それまでは同じ 2 つの関数が 4 回とも破棄だった。
  - パッケージの指定は、同じ関数を選び直して費用がかさむことがある（採用 4・破棄 2、$6.69）。
  - 1 サイクルの `--max-cost` は $2.5 を目安にする。$1.5 では、次の呼び出しの上限（$1.2）を足して超えるため、直しの前で止まった。
- 品質は「どの版・モデル・件数で測ったか」と一緒に書く。測っていない対象やモデルに広げて書かない。
- モデルを替えたら、欠陥を混ぜた試験（`trial`）を流し直すと書く。
- 見送り・破棄の引き継ぎは、監査のあとに行う手順として書く。
- ゲートは、外から見える形とテストを変えないリファクタだけを判定できる。機能追加や不具合修正の検査には使えないと書く。
- CI や定期実行には繋がない。課金と取り込みの判断があるので、起動は人が行う。
- スキルには手順だけを書き、基準は `maintenance/docs/auto-refactor.md` へ任せる。
- 残ったクローンは、未取り込みの採用コミットが無く、証跡がクローンの外にあることを確かめ、ユーザーの了承を得てから消す。了承を得た 29 個は 2026-12-25 に消した。通し確認のクローンも、取り込みのあとに消した。`mvp1` に残っていた `execute_remove_locked` の分割は、同じ関数がその後別の形で整理されて当たらないので、取り込まずに消した。

## ルール更新ポイント

- `finding-refactor-targets` に、自動で回す場合の入口を書く。対象はユーザーと決めるという規則は、指定する使い方ではそのまま守る。例外は、全体から選ぶ使い方だけに書く。
- `repo-layout.md` の「リポジトリ都合」の置き場所に `maintenance/auto-refactor` を足す。
- `SKILL.md` を変えたら `meta.version` を上げる。

## 作業単位

- [x] 文書とスキル（`maintenance/docs/auto-refactor.md`・`running-auto-refactor`・`maintenance/auto-refactor/` の入口）
- [x] 既存文書の更新（矛盾の解消と一覧への追加）
- [x] 初見での通し確認と、詰まった箇所の修正（[記録](progress/05-first-time-run.md)）
- [x] 通し確認で採用された 1 件の取り込み
- [x] 残ったクローンの片付け

## 進め方

文書はメインが書き、確認は文脈を持たないサブエージェントに任せる。「文書とスキル」「既存文書の更新」「初見での通し確認」をそれぞれ 1 つの TODO とする。
