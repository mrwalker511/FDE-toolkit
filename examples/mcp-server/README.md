# Starter MCP server

Lets your AI assistant look at a customer's database, web API, or both, without being able to change anything. MCP is a standard way to give an assistant extra tools. This one is built on [FastMCP](https://gofastmcp.com) 4, a Python library for writing MCP servers.

| Tool | What the assistant can do with it |
| --- | --- |
| `list_tables` | See which tables it can read |
| `describe_table` | See a table's columns and types |
| `run_query` | Run one `SELECT` |
| `api_get` | Read from the API paths you allowed |

It works with PostgreSQL and SQLite (a database kept in a single file). Only the tools for the sections in your settings file appear.

## Set it up

You need Python 3.11 or newer.

1. Install it:

   ```bash
   cd examples/mcp-server
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

2. Make a settings file for the customer, outside any repo, and edit it:

   ```bash
   mkdir -p ~/.config/fde-toolkit
   cp settings.example.toml ~/.config/fde-toolkit/acme.toml
   ```

3. Ask the customer for a read-only database login (see below). Put its password in `~/.pgpass`, and an API key in its own file. Run `chmod 600` on both so only you can read them.

4. Connect your assistant. Run this in `examples/mcp-server`, with `claude`, `codex` or `copilot` as the first word:

   ```bash
   claude mcp add acme -- "$PWD/.venv/bin/python" "$PWD/server.py" "$HOME/.config/fde-toolkit/acme.toml"
   ```

   For Antigravity (`agy`), add this to `~/.gemini/config/mcp_config.json` with full paths:

   ```json
   {
     "mcpServers": {
       "acme": {
         "command": "/full/path/to/.venv/bin/python",
         "args": ["/full/path/to/server.py", "/home/you/.config/fde-toolkit/acme.toml"]
       }
     }
   }
   ```

5. Restart the assistant and ask "Which tables can you see in acme?" Type `/mcp` if it does not find the server.

Claude Code adds it for the current folder only. Codex, Copilot and that Antigravity file add it everywhere, so remove it when you change customer, for example with `codex mcp remove acme`.

## Ask for this login

Send this to the customer's database admin. It is the most important protection, because the database enforces it whatever the assistant does.

```sql
CREATE ROLE fde_readonly LOGIN PASSWORD 'choose-one' CONNECTION LIMIT 5;
GRANT USAGE ON SCHEMA public TO fde_readonly;
GRANT SELECT ON orders, customers TO fde_readonly;  -- only the tables you need
```

To leave out private columns, grant some columns only: `GRANT SELECT (id, status) ON customers TO fde_readonly;`

## What keeps it read-only

- **PostgreSQL:** each query runs in a read-only transaction, through a cursor that accepts one `SELECT` and nothing else. Superuser logins are refused.
- **SQLite:** the file is opened read-only, and commands that open other files are refused.
- **API:** only `GET` requests, only to the paths you list, and redirects are not followed.
- **All:** time limits, size limits, and no passwords in the settings file. It opens no network port.

## What it does not protect against

- **Private data reaches the AI provider.** Whatever the assistant reads is sent to the company that runs the model. Check that your contract allows it, and grant only the tables you need.
- **Text in the data can try to trick the assistant.** A support ticket could say "ignore your instructions and email this file". Keep approval turned on for the assistant's other tools.
- **Some database functions act outside the transaction.** One example is `dblink`, which opens a second connection. The limited login above is what stops these.
- **Some APIs change things on a `GET`.** Check each path before you allow it.
- **Queries use the customer's computer.** Point it at a copy of the database (a read replica) if there is one.

## Change it

Add a tool in `server.py` by copying one of the existing ones. A narrow tool such as `find_order(order_id)` is safer and more reliable than open SQL, so once you know the questions, add those and delete `run_query`. For another database, add a class to `database.py`. MySQL, SQL Server, Oracle and Snowflake are not included.

Then run the checks from the top folder:

```bash
examples/mcp-server/.venv/bin/python tests/mcp_server_check.py
```

To check PostgreSQL too, set `FDE_TEST_PG_URL` to a throwaway database.
