# ChatGPT Codex

Install with `./install.sh codex` from the top folder, then restart Codex.

- **You must approve the hooks once.** Type `/hooks` in Codex, review them and trust them. Codex skips them until you do, and asks again if their settings change.
- `hooks.json` is merged into `~/.codex/hooks.json`.
- Codex only accepts a changed command if the hook also answers "allow", so the trimmer does that for plain test commands. Codex's sandbox still applies to them.
- Skills go in `~/.agents/skills`, which Copilot CLI also reads. Type `/skills` to see them, or `$fde-map-codebase` to use one.
- Codex may show itself only skill names, not descriptions, when it picks a skill. If it misses one, name it yourself.
- Ready-made settings: `fde-use-config codex`

Docs: [Hooks reference](https://learn.chatgpt.com/docs/hooks)
