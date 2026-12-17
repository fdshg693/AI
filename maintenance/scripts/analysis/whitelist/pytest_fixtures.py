"""vulture whitelist: pytest fixtures requested only for their side effect.

A test asks for these by parameter name and never reads the value, which vulture
reports as an unused variable (confidence 100). Listing the names here counts
them as used. Not imported by anything; excluded from the analysis targets.
"""

# ruff: noqa: B018, F821

clean_hook_env  # agent-compat/hooks/agent-tooling/tests/claude_hooks
clean_tables  # mcps/memo/src/memo/tests
macos_cli  # workflow/automation/tests/timer
