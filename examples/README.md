# Examples

## Config files

Run `fde-use-config` to list these and `fde-use-config NAME` to set one up. It never overwrites a file. JSON settings are merged and your own values win. For other files you see the difference and decide. Values like `acme` are placeholders to replace.

| Name | What it sets |
| --- | --- |
| `claude-code` | Allows safe commands, asks before `git push`, `kubectl`, `terraform` and `aws`, blocks secret files, and deletes old sessions after 14 days |
| `antigravity` | The same rules for Google's `agy`, and keeps it inside the project folder |
| `copilot` | Asks before changes and turns off memory between sessions, so one customer's details don't reach another |
| `codex` | Edits only the project folder, and commands get no internet unless you approve |
| `codex-readonly` | A look-but-don't-change mode for customer systems: `codex --profile readonly` |
| `project` | An `AGENTS.md` template with project instructions, plus the one-line `CLAUDE.md` that points to it. All four assistants read them. |
| `git` | Safer pull and push, a different email per customer, and no commits with a guessed email |
| `ssh` | Jump hosts, and a separate key per customer |
| `aws` | Browser sign-in instead of stored keys, with a read-only profile first |
| `psql` | Starts read-only and stops queries after 30 seconds |
| `shell` | Adds `where-am-i`, `use-ca FILE` for company certificates, and `use-proxy URL` |

No model is set in any assistant config, so each one keeps using its own current default.

## MCP server

[`mcp-server/`](mcp-server) connects an assistant to a customer's PostgreSQL or SQLite database, or a web API, for reading only. Its README has the setup steps for all four assistants.

## Python code

```bash
cd examples/python
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python claude_extract.py < ticket.txt
python claude_tools.py ../.. "What does install.sh do?"
```

| Job | Claude | OpenAI | Gemini |
| --- | --- | --- | --- |
| Turn a messy message into checked data | `claude_extract.py` | `openai_extract.py` | `gemini_extract.py` |
| Let the model read files to answer a question | `claude_tools.py` | `openai_tools.py` | `gemini_tools.py` |
| Sign in with | `ant auth login` or `ANTHROPIC_API_KEY` | `OPENAI_API_KEY` | `GEMINI_API_KEY` |
| Change the model with | `CLAUDE_MODEL` | `OPENAI_MODEL` | `GEMINI_MODEL` |

The `ant` sign-in tool: <https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart>

Each one sets a time limit, retries network errors, checks that the answer is complete, and explains failures in plain words. The file tools are limited to one folder and refuse secret files. That limit is in `folder_tools.py`, because a prompt alone cannot enforce it.

**Before you send customer data**, check that your contract allows it and how long the provider keeps it. The default Claude model here, Claude Opus 5.6, needs 30-day data retention. If your account has a zero-retention agreement, set `CLAUDE_MODEL=claude-opus-5-5`. The OpenAI examples ask for responses not to be stored. Never send customer data to the free Gemini tier: Google uses it to improve its products and people may read it. The paid tier does not do that. See the [Gemini API terms](https://ai.google.dev/gemini-api/terms).
