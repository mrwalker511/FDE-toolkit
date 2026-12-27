# Google Antigravity CLI (`agy`)

Install with `./install.sh antigravity` from the top folder, then restart `agy`. Type `/hooks` to see what is loaded.

**Why `agy` and not Gemini CLI?** Google moved free, AI Pro and AI Ultra accounts to Antigravity CLI on June 18, 2026. It says Gemini CLI is now for companies on Gemini Code Assist Standard or Enterprise, and is not tuned for Gemini 4. See [Google's note](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/) and the [Gemini CLI page](https://www.npmjs.com/package/@google/gemini-cli).

- **Built from Google's docs and not yet run inside `agy` itself.** Check it once: ask `agy` to run `cat .env` in a test folder. It should be blocked.
- `hooks.json` is merged into `~/.gemini/config/hooks.json`.
- `hooks/antigravity.sh` translates between Antigravity's format and the shared hooks.
- Test output is trimmed after the command runs, so your permission rules are not affected.
- Skills go in `~/.gemini/config/skills`, which the Antigravity app also reads.
- Ready-made settings: `fde-use-config antigravity`
- If a hook crashes, Antigravity carries on as if it was not there. The toolkit answers "deny" when it cannot read a tool call, but a missing script means no protection. Run the installer again if you move things.

Docs: [Hooks](https://antigravity.google/docs/hooks), [Settings](https://antigravity.google/docs/settings), [Permissions](https://antigravity.google/docs/permissions)
