#!/usr/bin/env python3
"""PreToolUse hook for Bash `gh pr create` and `gh api .../pulls`: allow or ask.

allow: any PR in scylladb/qa-tasks; a draft PR with the review disclaimer in a non-scylladb repo (own forks).
ask:   everything else - a non-draft PR, any PR in another scylladb/* repo (draft or not), a stacked PR
       (--base is not main/master/next/branch-*), a draft without the disclaimer, an unknown target repo,
       and PR creation through `gh api`.
The disclaimer marker must appear in --body/-b text or in the --body-file/-F file.
"""
import json
import re
import shlex
import subprocess
import sys

MARKER = "not reviewed yet"
DEFAULT_BASE = re.compile(r"(main|master|next|branch-.+)")
REMOTE_URL = re.compile(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$")


def flag_value(tokens, *flags):
    for flag in flags:
        if flag in tokens and tokens.index(flag) + 1 < len(tokens):
            return tokens[tokens.index(flag) + 1]
    return ""


def target_repo(tokens, cwd):
    repo = flag_value(tokens, "--repo", "-R")
    if repo:
        return repo
    # ponytail: path-based guess for qa-tasks checkouts, then the git remote (upstream first: gh targets the parent of a fork)
    if re.search(r"/projects/qa-tasks", cwd):
        return "scylladb/qa-tasks"
    for remote in ("upstream", "origin"):
        try:
            url = subprocess.run(["git", "-C", cwd or ".", "remote", "get-url", remote],
                                 capture_output=True, text=True, timeout=3).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            continue
        m = REMOTE_URL.search(url)
        if m:
            return m.group(1)
    return ""


def decide(command, cwd=""):
    if re.search(r"\bgh\s+api\b[^|;&]*repos/[\w.-]+/[\w.-]+/pulls(\s|$|\?|[\"'])", command) and not re.search(
            r"(-X|--method)\s+GET\b", command):
        return "ask", "gh api on a /pulls endpoint can create a PR: use gh pr create so the PR rules apply"
    if not re.search(r"\bgh\s+pr\s+create\b", command):
        return None
    try:
        tokens = shlex.split(command)
    except ValueError:
        return "ask", "gh pr create: could not parse the command"
    repo = target_repo(tokens, cwd)
    if repo.endswith("scylladb/qa-tasks"):
        return "allow", "qa-tasks PRs never ask"
    base = flag_value(tokens, "--base", "-B")
    summary = f'{repo or "unknown repo"} <- {base or "default base"}: {flag_value(tokens, "--title", "-t")}'
    if not repo:
        return "ask", f"could not determine the target repo ({summary})"
    if "--draft" not in tokens and "-d" not in tokens:
        return "ask", f"non-draft PR needs fruch's approval ({summary})"
    if base and not DEFAULT_BASE.fullmatch(base):
        return "ask", f"stacked PR: are the earlier PRs reviewed? ({summary})"
    if repo.startswith("scylladb/"):
        return "ask", f"draft PR in a scylladb repo: confirm it should open ({summary})"
    body = command
    body_file = flag_value(tokens, "--body-file", "-F")
    if body_file:
        try:
            with open(body_file) as f:
                body = f.read()
        except OSError:
            return "ask", f"draft PR: body file unreadable ({summary})"
    if MARKER in body.lower():
        return "allow", f"draft PR with the review disclaimer ({summary})"
    return "ask", f'draft PR without the disclaimer ("{MARKER}") ({summary})'


def main():
    data = json.load(sys.stdin)
    result = decide(data.get("tool_input", {}).get("command", ""), data.get("cwd", ""))
    if result is None:
        return
    decision, reason = result
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason,
    }}))


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        marked = "--body '> Draft - Not reviewed yet.'"
        assert decide("git status") is None
        assert decide("gh pr create --title x --body y", "/home/fruch/projects/qa-tasks-worktrees/a")[0] == "allow"
        assert decide("gh pr create -R scylladb/qa-tasks --base feat --title x")[0] == "allow"
        assert decide(f"gh pr create -R scylladb/scylla-cluster-tests --draft --title x {marked}")[0] == "ask"
        assert decide(f"gh pr create -R scylladb/scylla-qa-internal --draft --title x {marked}")[0] == "ask"
        assert decide("gh pr create -R scylladb/scylla-cluster-tests --title x")[0] == "ask"
        assert decide(f"gh pr create -R fruch/latte --draft --title x {marked}")[0] == "allow"
        assert decide(f"gh pr create -R fruch/latte --draft --base main --title x {marked}")[0] == "allow"
        assert decide(f"gh pr create -R fruch/latte --draft --base branch-2026.1 --title x {marked}")[0] == "allow"
        assert decide(f"gh pr create -R fruch/latte --draft --base am/pr-1 --title x {marked}")[0] == "ask"
        assert decide("gh pr create -R fruch/latte --draft --title x --body hi")[0] == "ask"
        assert decide("gh pr create -R fruch/latte --title x")[0] == "ask"
        assert decide("gh api repos/scylladb/scylla-cluster-tests/pulls -X POST -f title=x")[0] == "ask"
        assert decide("gh api repos/scylladb/scylla-cluster-tests/pulls/12/comments") is None
        assert decide("gh api repos/scylladb/scylla-cluster-tests/pulls -X GET") is None
        reason = decide("gh pr create -R scylladb/scylla-cluster-tests --draft --base am/x --title 'fix y'")[1]
        assert "scylladb/scylla-cluster-tests <- am/x: fix y" in reason
        print("ok")
    else:
        main()
