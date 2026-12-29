# FDE Toolkit

Small safety and time-saving tools for a Forward Deployed Engineer who uses AI coding assistants inside customer environments. They work in Claude Code, Google Antigravity CLI (`agy`), GitHub Copilot CLI and ChatGPT Codex.

There are four kinds of tool:

- **Hooks** run by themselves at a set moment, such as just before a shell command.
- **Skills** are written instructions the assistant follows for one kind of job, such as writing a handoff.
- **Scripts** collect facts or set things up. Skills use some of them, and you can run them all yourself.
- **Examples** are config files and Python code to copy.

## Hooks

| Tool | When it runs | What it does |
| --- | --- | --- |
| `trim-test-output` | Before a test command | Keeps the last 100 lines of output so long test runs don't fill the assistant's memory. The pass or fail result is kept. |
| `block-dangerous-commands` | Before a shell command | Stops commands that are hard to undo, such as `rm -rf ~`, `git push --force`, `terraform destroy`, `kubectl delete` and `DROP TABLE`. The assistant is told to hand the command to you. |
| `protect-secrets` | Before opening a file or running a command | Stops the assistant from opening `.env` files, private keys, cloud logins and Terraform state. |
| `session-context` | When a session starts | Tells the assistant the branch, the project type and the active AWS, Google Cloud, Azure, Kubernetes and Terraform targets. Warns if one looks like production. |
| `log-commands` | After a shell command | Saves what was run, when and where, so you can answer "what did you change?" |

## Skills

Ask for the job in plain words, or name the skill: `/fde-map-codebase` in Claude Code, Antigravity and Copilot CLI, `$fde-map-codebase` in Codex.

| Skill | Use it to |
| --- | --- |
| `fde-scope-request` | Turn a vague customer request into a one-page plan with clear limits |
| `fde-map-codebase` | Understand a customer's codebase on day one |
| `fde-check-environment` | Find missing tools, blocked hosts and proxy or certificate problems before they cost a day |
| `fde-debug-integration` | Find which side of an API, webhook or login is failing, with proof |
| `fde-plan-production-change` | Write a runbook with checks and a rollback before a risky change |
| `fde-write-handoff` | Write a handoff or status update from the work that was really done |

## Scripts

Installed in `~/.fde-toolkit/bin`. Add that folder to your `PATH` to run them by name. Each one explains itself with `--help`.

| Script | What it does |
| --- | --- |
| `fde-use-config NAME` | Puts an example config in the right place without overwriting yours |
| `fde-config-check` | Finds broken or risky settings: saved passwords, approval turned off, files others can read, certificate checks turned off |
| `fde-ask all "question"` | Asks one question to every assistant you have, so you can compare answers |
| `fde-repo-map` | One-page overview of a repo: file types, key files, commands, and what changes most |
| `fde-env-check host:port ...` | Lists tool versions, disk space and proxy settings, and tests whether hosts can be reached |
| `fde-http-probe URL` | Says why a URL fails: name lookup, firewall, certificate, login or server |
| `fde-redact --pii app.log` | Hides passwords, keys, emails and IP addresses so a log is safer to share |
| `fde-work-summary --days 7` | Lists commits, unfinished changes and the commands your assistants ran in a repo |

## Examples

[`examples/`](examples) has ready-made settings for all four assistants and for git, SSH, AWS, PostgreSQL and your shell. It also has Python code for calling Claude, OpenAI and Gemini, and a [starter MCP server](examples/mcp-server) that lets an assistant read a customer's database or API without changing it.

```bash
fde-use-config               # list the config examples
fde-use-config claude-code   # set one up
fde-config-check             # check the result
```

## Install

You need `bash`, `git`, `curl` and `jq` (a small tool for reading JSON).

```bash
./install.sh all            # or: claude-code, antigravity, copilot, codex
./install.sh --uninstall all
```

This installs for your user account only, so nothing is added to a customer's repo. Your existing settings are kept, and a copy of each settings file is saved next to it ending in `.fde-backup`. After a `git pull`, run it again to update.

## Folders

- [`claude-code/`](claude-code), [`antigravity/`](antigravity), [`copilot/`](copilot), [`codex/`](codex): the settings and notes for each assistant
- `hooks/`, `skills/`, `bin/`: the tools themselves, shared by all four so a fix only has to be made once
- `tests/`: run `tests/run.sh` after any change

## Good to know

- **These catch mistakes, not attacks.** A determined assistant could still get around them, for example by reading a secret from inside a Python script. Keep using least-privilege logins at customers.
- **To allow dangerous commands for one session**, start the assistant with `FDE_ALLOW_DANGEROUS=1`, for example `FDE_ALLOW_DANGEROUS=1 claude`.
- **Logs** are in `~/.fde-toolkit/logs`, readable only by you. Common password and token formats are hidden, but read a log before you share it. Uninstalling leaves the logs in place.
- **Check the customer's rules** on command logging and AI tools before you use this on their machines.
