#!/usr/bin/env bash
# PreToolUse hook (Bash): reject commands that use `cd` as a command word:
# at the start, or after && || ; | ( or a newline.
# `cd X && cmd` compounds trigger permission prompts and auto-mode denials;
# exit 2 blocks the call and feeds stderr back to Claude so it retries without cd.
# Also blocks staging_trigger.py piped output and ls/test/stat on .venv paths.
# ponytail: regex on the raw string, so `cd` inside a quoted string after ; or && also trips it.
cmd=$(jq -r '.tool_input.command // empty')
re=$'(^|[;&|(\n])[[:space:]]*cd([[:space:]]|$)'
if [[ "$cmd" =~ $re ]]; then
    echo "Blocked: don't use cd in Bash commands (not at the start, not after && or ;). The session cwd is already the right checkout; use absolute paths or 'git -C <dir>' / tool flags like 'make -C', 'npm --prefix', 'uv --directory'." >&2
    exit 2
fi
re_stg='staging_trigger\.py[^|]*\|'
if [[ "$cmd" =~ $re_stg ]]; then
    echo "Blocked: no pipe after staging_trigger.py. Redirect to a scratchpad file (> <file> 2>&1) or use -o <file>.yaml, then Read the file." >&2
    exit 2
fi
re_venv=$'(^|[;&|(\n])[[:space:]]*(ls|test|stat)[[:space:]][^;&|\n]*/\\.venv'
if [[ "$cmd" =~ $re_venv ]]; then
    echo "Blocked: don't probe a .venv path with ls/test/stat. Run Python through 'uv run --directory <root> ...' instead." >&2
    exit 2
fi
exit 0
