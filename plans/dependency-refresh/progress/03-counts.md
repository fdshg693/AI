# 段階 C・D の件数の内訳

`uv lock --upgrade --dry-run` の更新 92 件を、版の番号だけで分けた。

- メジャー 12: `cachetools`・`caio`・`cryptography`・`cyclopts`・`fastmcp`・`fastmcp-slim`・`mcp`・`openai`・`sse-starlette`・`uuid-utils`・`websockets`・`xxhash`
- 0.x のマイナー 18: `fastapi`・`httpx`・`langsmith`・`ruff`・`typer`・`uvicorn` など
- 互換性のある範囲 62

`pnpm outdated -r` の 35 件は、メジャー 9（`@types/node`・`@astrojs/react`・`@linear/sdk`・`dotenv`・`js-yaml`・`jsdom`・`secretlint`・`tsup`・`typescript`）と、互換性のある範囲 26。
