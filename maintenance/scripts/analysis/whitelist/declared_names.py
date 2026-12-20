"""vulture whitelist: names that are declared on purpose but never read by name.

Fields of a TypedDict, dataclass or pydantic model that document or carry a
data shape, public API of a library, attributes read by a third-party package,
and names that only label test data. Not imported by anything; excluded from
the analysis targets.
"""

# ruff: noqa: B018, F821

# Fields of a data shape
scenario_id  # agent-compat/hooks/agent-tooling/.../common/rules.py (MatchedRule)
api_key_present  # tools/web-research/tav-cli/tav_core/result_contract.py (EnvironmentInfo)
raw_content  # tools/web-research/tav-cli/tav_core/tavily_types.py (Tavily response)
favicon  # tools/web-research/tav-cli/tav_core/tavily_types.py (Tavily response)
response_time  # tools/web-research/tav-cli/tav_core/tavily_types.py (Tavily response)
stop_requested  # workflow/playwright-app/scripts/server/schemas.py (StopResponse body)
intent  # workflow/playwright-app/scripts/vertical_slice/story.py (required key of a story file)

# Public API of a library
exit_status  # tools/interactive-cli-wrapper/icw_core/session.py (InteractiveSession)

# Read by a third-party package
_token_validator  # mcps/dynamic_prompt/server/src/dynamic_prompt/main.py (fastmcp GoogleProvider)

# Test data and classes whose definition is the test
E  # agent-compat/logs/agent-logs/tests/test_antigravity.py (session id that must be skipped)
E1  # agent-compat/logs/agent-logs/tests/test_copilot.py (session id that must be skipped)
Bad  # workflow/agentflow/src/agentflow/cores/test_core_contract.py (the class statement raises)
