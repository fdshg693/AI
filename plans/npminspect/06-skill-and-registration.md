---
type: Plan Step
---

# Step 6: 使い方スキルと登録

> [05-diff.md](05-diff.md) の続き。

## やること

`inspecting-npm-packages` スキルを `my-tools` に足し、ツールを登録する。既存のスキルと文書に境界を書く。

## 読むべきファイル・実行推奨Grep

**スキルの形を合わせるため（優先度: 高）**

- `tools/_plugin/my-tools/skills/inspecting-python-libraries/`（`SKILL.md`・`README.md`）
- `maintenance/docs/tool-companion-skills.md`、`writing-skill` スキル

**登録の決まりを確認するため（優先度: 高）**

- `maintenance/docs/repo-tools-config.md`、`maintenance/docs/device-setup.md`
- Grep: `pyinspect|inspecting-python-libraries` — 併記する場所の洗い出し

## 触るファイル

### 新規

- `tools/_plugin/my-tools/skills/inspecting-npm-packages/SKILL.md`・`README.md`

### 変更（`tools/`）

- `README.md` — 「カテゴリに入れていないツール」に 1 行
- `_plugin/my-tools/skills/use-context/SKILL.md`・`grep-app/SKILL.md` — 配布物を読むときの行き先に npm を足す
- `_plugin/my-tools/skills/inspecting-python-libraries/SKILL.md` — npm は対象外と 1 行

### 変更（アンブレラ）

- `registry/repo-tools.yaml` — `npminspect`（`path`・`install`・`description`。`release` は付けない）
- `registry/device-setup.yaml` — `no_setup` のツールに名前だけを足す。任意の環境変数は、スキルの `requires_env` に無いまま載せると検査に落ちる
- `skill-tools.example.yaml` — `install_skills` に追加
- `maintenance/plugin/skills/discovering-skills/BEST_PRACTICES.md`・`patterns/external-doc-research.md`
- `maintenance/docs/tools-directory-layout.md` — カテゴリ外の例に追加

## 決定事項・注意点／落とし穴

- `inspecting-python-libraries` に統合せず、別のスキルにする。前提の CLI が違い、`requires_repo_tools` と `allowed-tools` を分けたほうが、片方だけ入れた端末でも正しく動く。
- 判断フローで先に見るのは、手元の `node_modules` にその版があるか。あって、ファイルを読むだけなら CLI は要らない。公開名の一覧・定義の検索・版の比較・未導入のパッケージのときに `npminspect` を使う。
- 使っている版は `pnpm-lock.yaml` などから読んで `name@version` にする。`package.json` の範囲をそのまま渡さない。
- 型定義の無いパッケージでは、索引の案内に従って `@types/<name>` を引く。ただし実装と版がずれることがあるので、挙動は本体のソースで確かめる。
- インストールは `pnpm install`・`pnpm build`・`pnpm add -g .` の順（`openrouter-models` と同じ）。`dist/` は Git に入らない。
- `registry/repo-tools.yaml` に無い CLI を参照するスキルは検査で止まる。アンブレラの登録（`repo-tools.yaml`・`device-setup.yaml`）を作業ツリーに書いてから `tools/` をコミットし、続けて登録とポインタをアンブレラでコミットする。
- 生成物（ルートの `repo-tools.yaml`、カタログ、`CATALOG.md`、`docs/integrations/device-setup.md`）は手で直さない。
- スキルを変えたら `meta.version` を上げる。

## 実行中に判明した変更

- サブエージェントの検証で、`--diff` の `No differences` が非公開の型の変更を含まないことと、実装の場所の案内が外れる例が分かった。スキルに確かめ方を書き、CLI の課題は [99-wrap-up.md](99-wrap-up.md) の報告事項に足した。

## ルール更新ポイント

- `maintenance/docs/tools-directory-layout.md` の例に `npminspect` を足す。新しい規約は無い。

## 作業単位

- [x] スキル・登録・既存スキルの境界（`tools/` とアンブレラの 2 段階で 1 組）
- [x] 保守用の文書と `skill-tools.example.yaml`

## 進め方

- **実行主体**: メインエージェント。スキルを書いた後、`changing-skills-and-tools` の手順で影響範囲を確かめる。
- 検証: グローバルに入れた `npminspect` を使い、スキルだけを渡したサブエージェントに「`zod` 4 の文字列スキーマのメソッドのシグネチャを調べる」「`hono` の 2 つの版の違いを調べる」を解かせ、迷った箇所を直す。
