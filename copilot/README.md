# GitHub Copilot

Install with `./install.sh copilot` from the top folder, then restart Copilot CLI.

- `hooks.json` is installed as `~/.copilot/hooks/fde-toolkit.json`.
- **This covers Copilot CLI**, the terminal app. It does not cover the Copilot cloud agent on github.com, which only reads hooks stored in the repo under `.github/hooks/`. Copilot inside VS Code has not been tested.
- Copilot blocks every matching tool call if a "before" hook crashes or is missing. If everything is suddenly blocked, check that `jq` is installed and run the installer again.

Docs: [Hooks reference](https://docs.github.com/en/copilot/reference/hooks-reference)
