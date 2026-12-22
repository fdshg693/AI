# 完了記録

- **完了範囲（2026-12-22）**: Step 1〜3。棚卸し、更新の仕組みの調査、範囲の決定。決定は [../03-proposal.md](../03-proposal.md) の「決定内容」にある。
- **検証**: `lint_plans.py` でプランの整合を確認した。依存・設定・CI は変更していない。
- **計画との差分**: 範囲の案に、初版に無かった「0.x のマイナーはメジャーと同じ扱い」「テストの無いものは段階 A」を足した。GitHub Actions の固定方法は決めずに後続へ回した。
- **残っている作業**: ルールの整備と試験的な適用は、後続プラン [dependency-policy](../../dependency-policy/00-overview.md) で行う。このフォルダは、後続プランが終わるまで消さない。

## 段階 C・D の件数の内訳

`uv lock --upgrade --dry-run` の更新 92 件を、版の番号だけで分けた。

- メジャー 12: `cachetools`・`caio`・`cryptography`・`cyclopts`・`fastmcp`・`fastmcp-slim`・`mcp`・`openai`・`sse-starlette`・`uuid-utils`・`websockets`・`xxhash`
- 0.x のマイナー 18: `fastapi`・`httpx`・`langsmith`・`ruff`・`typer`・`uvicorn` など
- 互換性のある範囲 62

`pnpm outdated -r` の 35 件は、メジャー 9（`@types/node`・`@astrojs/react`・`@linear/sdk`・`dotenv`・`js-yaml`・`jsdom`・`secretlint`・`tsup`・`typescript`）と、互換性のある範囲 26。
