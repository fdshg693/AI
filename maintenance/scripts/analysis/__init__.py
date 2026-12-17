"""Static analysis for refactoring candidates (``just analyze``).

Read-only: lists target files from the git index, runs each collector and writes
the findings under ``temp/static-analysis/`` (gitignored). Not wired into
lefthook or CI. Conventions: maintenance/docs/static-analysis.md.
"""
