"""vulture whitelist: parameters fixed by the signature being overridden or called back.

The caller passes them, so they cannot be dropped even though the body never
reads them. Not imported by anything; excluded from the analysis targets.
"""

# ruff: noqa: B018, F821

indentless  # templates/core/knowledge-vault/.../vaultlib.py (yaml.Dumper.increase_indent)
option_string  # tools/llm/aim/aim_cli.py (argparse.Action.__call__)
signum  # workflow/agentflow/.../copilot_cli/testdata/fake_copilot.py (signal handler)
