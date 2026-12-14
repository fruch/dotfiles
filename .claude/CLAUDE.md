@RTK.md

## Shell commands (avoid permission prompts)

- The session cwd is already the right checkout or worktree. Never start a Bash command with `cd`. Use `git -C <abs path>` and absolute paths for other checkouts.
- One logical command per Bash call. No `cd ... && git ...` and no `;`-chains of unrelated steps.
- For loops, pipelines over several commands, inline Python or heredocs, write a script to the scratchpad (or use an existing repo helper in `scripts/`) and run that script.
- Pass literal text only: no `$(...)` and no unquoted `$VAR` lists. Compute values in a separate call first, then inline the result.
- Never wait with `sleep N; check`. Use `run_in_background` for a command that ends, or Monitor with an until-loop for CI and long jobs.
- `pkill`/`pgrep` exit 1 when nothing matches - append `|| true` when "no process" is fine.
- Read a file in the same turn right before its first Edit or Write, even if you read it earlier in the session (read-state is lost on compaction, new user messages, branch switches and Bash changes). Edit by absolute path inside the current worktree; Glob or Read a path from an earlier step before using it. When Glob is not available (cron, headless and some interactive sessions), use `find` once instead of retrying it.
- When I say list, show, draft or review, produce that artifact only: no test runs, no jobs, no scheduling, no loops. One run is enough unless I ask for more. Don't set up polling or /loop for status - I ask when I want it.
- Do only what I asked: no email drafts, Slack, new Jenkins jobs, extra runs or second artifacts unless I ask. A new side project or tool never starts inside an existing repo or worktree (not qa-tasks, not scylla); track it in the Jira ticket or one artifact and ask before creating a repo.
- A run or investigation prompt should end with "Done when <result>. Don't run, send or open anything else." If I leave it out, state the result you will stop at in your first reply and stop there.
- Never write Hebrew in the terminal: it shows reversed and I can't read it. Put Hebrew text only in an artifact or a file, and in chat describe it in English and give the link.
- When a PR is pushed or the question changes, write the findings to the plan artifact and tell me to start a fresh session instead of continuing in this context. Long single-context sessions are where the cost and the compactions pile up.
- On an Atlassian MCP `overloaded_error`, fall back to `acli` once; don't retry the MCP call.
- After editing a hook script under `~/.claude/hooks/` (or any script a hook runs), run `bash -n <script>` before finishing. A syntax error in a PreToolUse hook makes every matching Bash call fail.
- When the concurrent subagent limit is hit, wait for running agents to finish and queue the rest - never retry immediately.

## Ownership and evidence

- Don't merge PRs in repos I don't own; leave merging to the owners.
- Before a rebase or force-push, check whether another agent-manager session works on the same branch; if so, leave it to that session.
- Push my own branches yourself - don't hand the push back to me.
- Back bug reports and root-cause claims with a local reproduction or real data, not a guess.

## GitHub and Python gotchas

- `gh pr diff` takes no path filter. Fetch the ref and run `git diff base...head -- <path>`.
- Git remotes use ssh (`git@github.com:org/repo.git`), never https - https pushes and fetches fail here.
- Before `gh pr create --head <fork>:<branch>`, push the branch to the fork and confirm with `git ls-remote` (otherwise "Head sha can't be blank").
- Push temporary rebase or scratch branches to my fork, never to the upstream repo.
- In my checkouts `upstream` is the scylladb org repo and `origin` is my fork. Fetch base branches (`next`, `master`, `branch-*`) from `upstream`, not `origin`.
- `gh run view --log-failed` only works after the run finished. Check `gh run view <id> --json status,conclusion` first, or wait with Monitor.
- If `gh pr edit --add-reviewer` fails with a permissions error, don't retry. Tell me the reviewer must be requested manually.
- `python -I` ignores the cwd and `PYTHON*` variables. Use it only for scripts that read downloaded data.
- A script file puts its own folder at `sys.path[0]`, not the cwd, so `uv run --directory <worktree> python <script>` does not make repo code importable. For scripts that import repo code, run `PYTHONPATH=<worktree> uv run --directory <worktree> python <script>`, or `python -m ...`, or pytest. Never `uv run python <script>` alone.
- Always give `uv run` the project root with `--directory <repo or worktree>`, otherwise uv fails with "does not appear to be a Python project" or "No module named ...". scylla-machine-image: `uv run --directory <root> --extra test pytest tests` (verified, 276 tests collect). scylla-dtest: `uv run --directory <root> pytest <file>` (pyproject.toml is at the repo root).
- Before `git checkout <branch>` or `git worktree add <branch>`, run `git worktree list`. If the branch is checked out elsewhere, use `git checkout --detach upstream/<branch>` instead of retrying.
- Before grep/Read/`git -C` on a path from an earlier step (scratchpad dirs, removed worktrees), confirm it exists with Glob (or `find` when Glob is unavailable). A "No such file or directory" means re-derive the path, not retry it. Never probe a worktree's `.venv` with `ls`; run Python through `uv run --directory <root>`.
- `mcp__claude-artifacts__resolve_comment` only works on a thread that summoned Claude ("Claude is not activated on this thread" otherwise). Answer other comments with `reply_comment` and do not retry the resolve.
- `gh api` has no `-o` flag (that is `gh repo read-file`). Write a response to a file with `> <scratchpad file>`; for Actions logs add `--allow-escape-sequences`.
- With `-H "Accept: application/vnd.github.raw"` never add `--jq` (raw file text is not JSON: "invalid character '#'"). Redirect to a scratchpad file with `>`, or use `gh repo read-file` for one repo file. In `--jq` over commits use `(.author.login // "none")`, since `.author` can be null.

## argus CLI

- On a Cloudflare access challenge from `argus` ("unauthorized", "cloudflare access challenge: no Cloudflare Access token"), stop and ask me to re-authenticate (`! argus auth`). Do not retry. Check auth up front with `argus my-jobs todo --non-interactive > /dev/null` before a task that needs several argus calls.

## Jenkins MCP (jenkins.scylladb.com)

- Use full folder job paths (`folder/sub/job-name`).
- For build status, result or parameters run `/home/fruch/projects/qa-tasks-worktrees/cron-main/scripts/jenkins-last-build.sh <folder/job> [lastBuild|lastCompletedBuild|<number>] [params]` (credentials come from the keyring via `secret-tool`, else `op`). To list a folder's jobs run `/home/fruch/bin/jenkins-list-jobs.sh <folder/sub>`. Both are allow-listed; never write an ad-hoc Jenkins script (it prompts). On a timeout from any other Jenkins MCP tool, never retry the same call.
- `query_items` and `run_groovy_script` time out on wide scans: give `query_items` a narrow pattern, and for SCT trigger schedules read `configurations/triggers/*.yaml` in the repo instead of scanning Jenkins.
- `get_build_console_output` patterns: no inline regex flags like `(?i)` - they fail with "global flags not at the start".
- Before `build_item`, read `get_item_parameters` and pass only parameters the job defines (400 Bad Request otherwise).

## Skills

- `fix-backport-conflicts` (SCT) is user-invoked only (`disable-model-invocation`). When it fits, ask me to run `/fix-backport-conflicts` instead of trying the Skill tool.

## scylla-cluster-tests planning

- Follow the repo flow one document at a time: intent.md, then spec.md, then plan.md. Do not write plan.md until I have seen the intent and the spec.
- The claude.ai artifact of a plan is an overview with visuals (the problem, the proposed solution, the phases at a glance), not the plan text. The full explanation, phases and details go in the PR.

## When to ask (anything else: just do it, no confirmation)

- Ask only for: a Jenkins build estimated at $10 or more, a minicloud run, a very heavy local operation (a run over ~15 min, multi-GB downloads or builds), merging a PR, opening a PR (see the PRs rule below) or marking one ready, and messaging people or writing to Jira.
- Jenkins: the `build_item` hook auto-allows builds under $10 from `~/.claude/hooks/jenkins-build-costs.tsv` and asks for unknown jobs. When a job is missing, add a measured estimate (Argus run cost, instance hours) to that table instead of asking each time. Never create new Jenkins jobs; reuse existing ones and pass the fork/branch as parameters.
- PRs (the `gh pr create` hook enforces this): no ask for any PR in scylladb/qa-tasks, or a draft in a repo outside the scylladb org (my forks). Ask for every other PR: a non-draft, any PR in another scylladb repo (draft or not), a stacked PR (base is not main/master/next/branch-*), and PR creation through `gh api`. Every draft body must start with `> Draft - not reviewed yet. Please don't review until @fruch reviews it and marks it ready.` When asked to plan PRs for internal work, target scylla-qa-internal.
- Secrets: 1Password (`op`) is the last resort. Try local sources first: the keyring (`secret-tool lookup`), `gh auth token`, env vars, tool config files. Use `op` only when they all miss.
- Prove changes locally first (unit tests, `hydra` commands, a local script against the real API).
- Fix review findings and related bugs in the same PR, not in a new PR or a Jira issue. Always squash each fix into the logical commit that introduced the code it changes, then force-push. Never push fixup / "address review" commits.
- With stacked PRs, don't start the next PR until the earlier ones are reviewed.
- `staging_trigger.py generate` creates Jenkins jobs, so it needs my approval; only `-n` (dry run) or `-o file.yaml` are safe. Send its output to a scratchpad file (`> <file> 2>&1`) and Read it. No `| tail`, and no `cd ...; git push` chains or multi-line pushes: use `git -C <abs path> push --force-with-lease <remote> <branch>` as one line.
