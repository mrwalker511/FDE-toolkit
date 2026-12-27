# Claude Code

Install with `./install.sh claude-code` from the top folder, then restart Claude Code. Type `/hooks` to see what is loaded.

- `hooks.json` is merged into `~/.claude/settings.json`.
- **One permission rule is added:** `Bash(set -o pipefail)`. The trimmer changes `npm test` into `set -o pipefail; npm test 2>&1 | tail -n 100`. Without the rule, Claude Code asks for approval even if you already allowed `npm test`. The rule only covers that harmless shell setting. A test command you have not allowed still asks.
- In auto mode, Claude Code can sometimes refuse a command that a hook changed. Claude can then send the changed command itself.
- Skills go in `~/.claude/skills`. Type `/fde-` to see them.
- Ready-made settings: `fde-use-config claude-code`

Docs: [Hooks reference](https://code.claude.com/docs/en/hooks)
