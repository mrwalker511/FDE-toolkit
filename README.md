# FDE Toolkit

Small safety and time-saving tools for a Forward Deployed Engineer who uses AI coding assistants inside customer environments. They work in Claude Code, GitHub Copilot CLI and ChatGPT Codex.

Each tool is a **hook**: a small script that the assistant runs by itself at a set moment, such as just before a shell command.

## The tools

| Tool | When it runs | What it does |
| --- | --- | --- |
| `trim-test-output` | Before a test command | Keeps the last 100 lines of output so long test runs don't fill the assistant's memory. The pass or fail result is kept. |
| `block-dangerous-commands` | Before a shell command | Stops commands that are hard to undo, such as `rm -rf ~`, `git push --force`, `terraform destroy`, `kubectl delete` and `DROP TABLE`. The assistant is told to hand the command to you. |
| `protect-secrets` | Before opening a file or running a command | Stops the assistant from opening `.env` files, private keys, cloud logins and Terraform state. |
| `session-context` | When a session starts | Tells the assistant the branch, the project type and the active AWS, Google Cloud, Azure, Kubernetes and Terraform targets. Warns if one looks like production. |
| `log-commands` | After a shell command | Saves what was run, when and where, so you can answer "what did you change?" |

## Install

You need `bash` and `jq` (a small tool for reading JSON).

```bash
./install.sh all            # or: claude-code, copilot, codex
./install.sh --uninstall all
```

This installs for your user account only, so nothing is added to a customer's repo. Your existing settings are kept, and a copy is saved next to them ending in `.fde-backup`. After a `git pull`, run it again to update.

## Folders

- [`claude-code/`](claude-code), [`copilot/`](copilot), [`codex/`](codex): the settings and notes for each assistant
- `hooks/`: the scripts, shared by all three so a fix only has to be made once
- `tests/`: run `tests/run.sh` after any change

## Good to know

- **These catch mistakes, not attacks.** A determined assistant could still get around them, for example by reading a secret from inside a Python script. Keep using least-privilege logins at customers.
- **To allow dangerous commands for one session**, start the assistant with `FDE_ALLOW_DANGEROUS=1`, for example `FDE_ALLOW_DANGEROUS=1 claude`.
- **Logs** are in `~/.fde-toolkit/logs`, readable only by you. Common password and token formats are hidden, but read a log before you share it. Uninstalling leaves the logs in place.
- **Check the customer's rules** on command logging and AI tools before you use this on their machines.
