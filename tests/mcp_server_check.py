"""Checks examples/mcp-server through a real MCP client. Run by tests/run.sh.

Set FDE_TEST_PG_URL to a throwaway PostgreSQL database to check that too. The
login must own the database and must not be a superuser.
"""
import asyncio
import http.server
import os
import sqlite3
import sys
import tempfile
import threading
from pathlib import Path

SERVER = Path(__file__).parent.parent / "examples" / "mcp-server"
sys.path.insert(0, str(SERVER))
from fastmcp import Client  # noqa: E402
from fastmcp.client.transports import StdioTransport  # noqa: E402

from server import build_server  # noqa: E402

TOKEN = "topsecret-key"
requests: list[str] = []


class FakeApi(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        requests.append(self.path)
        path = self.path.split("?")[0]
        self.send_response({"/v1/tickets/404": 404, "/v1/tickets/move": 302}.get(path, 200))
        if path == "/v1/tickets/move":
            self.send_header("Location", "/admin")
        self.end_headers()
        self.wfile.write(b"x" * 60_000 if path == "/v1/tickets/big" else f"{self.path} {self.headers['Authorization']}".encode())

    def log_message(self, *args):
        pass


async def refused(client: Client, tool: str, args: dict, reason: str = "") -> None:
    result = await client.call_tool(tool, args, raise_on_error=False)
    assert result.is_error, f"should be refused: {args}"
    assert reason.lower() in result.content[0].text.lower(), f"{args}: {result.content[0].text}"


async def query(client: Client, sql: str) -> dict:
    return (await client.call_tool("run_query", {"sql": sql})).data


def cannot_start(settings: dict, reason: str) -> None:
    try:
        build_server(settings)
    except (ValueError, TypeError) as error:
        assert reason in str(error), error
    else:
        raise AssertionError(f"should not start: {settings}")


async def check_sqlite(tmp: Path) -> None:
    file = tmp / "shop.db"
    with sqlite3.connect(file) as conn:
        conn.executescript(
            "CREATE TABLE orders (id INTEGER NOT NULL, note TEXT);"
            "INSERT INTO orders VALUES (1, 'a'), (2, NULL), (9007199254740993, 'big id');"
        )
    before = file.read_bytes()
    settings = tmp / "shop.toml"
    settings.write_text(f'[database]\nurl = "sqlite:///{file}"\nmax_rows = 2\ntimeout_seconds = 1\n')

    # Start it as an assistant would: a separate program that talks over stdin and stdout.
    transport = StdioTransport(sys.executable, [str(SERVER / "server.py"), str(settings)])
    async with Client(transport) as client:
        tools = await client.list_tools()
        assert {t.name for t in tools} == {"list_tables", "describe_table", "run_query"}
        assert all(t.annotations.read_only_hint for t in tools)
        assert (await client.call_tool("list_tables")).data["rows"] == [["orders", "table"]]
        columns = (await client.call_tool("describe_table", {"table": "orders"})).structured_content["result"]
        assert columns[0] == {"column": "id", "type": "INTEGER", "nullable": False}, columns
        assert await query(client, "SELECT id, note FROM orders ORDER BY id") == {
            "columns": ["id", "note"], "rows": [[1, "a"], [2, None]], "more_rows_exist": True,
        }
        got = await query(client, "SELECT max(id), x'ff', printf('%.3000c', 'y') FROM orders")
        assert got["rows"][0][:2] == ["9007199254740993", "[1 bytes]"] and "[Cut: 3000" in got["rows"][0][2]
        for sql in (
            "DELETE FROM orders",
            "DROP TABLE orders",
            "SELECT 1; DELETE FROM orders",
            f"ATTACH '{tmp}/new.db' AS n",
            f"VACUUM INTO '{tmp}/copy.db'",
            "PRAGMA query_only = 0",
            "SELECT load_extension('x')",
            "CREATE TEMP TABLE t (a)",
        ):
            await refused(client, "run_query", {"sql": sql})
        endless = "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT count(*) FROM n"
        await refused(client, "run_query", {"sql": endless}, "too long")
    assert file.read_bytes() == before
    assert not (tmp / "new.db").exists() and not (tmp / "copy.db").exists()


async def check_api(tmp: Path) -> None:
    web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeApi)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    key = tmp / "api.key"
    key.write_text(TOKEN + "\n")
    key.chmod(0o600)
    url = f"http://127.0.0.1:{web.server_port}"
    settings = {"url": url, "allowed_paths": ["/v1/tickets"], "token_file": str(key)}
    async with Client(build_server({"api": settings})) as client:

        async def get(path: str, **params: str) -> dict:
            return (await client.call_tool("api_get", {"path": path, "params": params})).data

        assert [t.name for t in await client.list_tools()] == ["api_get"]
        assert await get("/v1/tickets/7", q="a b&c") == {
            "status": 200, "body": "/v1/tickets/7?q=a+b%26c Bearer [hidden]", "cut_short": False,
        }
        assert (await get("/v1/tickets/404"))["status"] == 404
        assert (await get("/v1/tickets/move"))["status"] == 302
        big = await get("/v1/tickets/big")
        assert big["cut_short"] and len(big["body"]) == 50_000
        seen = len(requests)
        for path in (
            "/admin", "/v1/ticketsecrets", "/v1/tickets/../users", "/v1/tickets/%2e%2e/users", "/v1/tickets/..",
            "//evil.example/v1/tickets", "http://evil.example/v1/tickets", "/v1/tickets\\..\\users",
            "/v1/tickets?admin=1", "/v1/tickets#x", "/v1/tickets\n", "v1/tickets", "",
        ):
            await refused(client, "api_get", {"path": path}, "not a")
        assert len(requests) == seen, "a refused path reached the API"
        assert "/admin" not in requests, "a redirect was followed"
    cannot_start({"api": {**settings, "allowed_paths": []}}, "allowed_paths")
    cannot_start({"api": {**settings, "url": "http://api.example"}}, "https")
    cannot_start({"api": {**settings, "url": "https://me:pw@api.example"}}, "token_file")
    if os.name == "posix":
        key.chmod(0o644)
        cannot_start({"api": settings}, "chmod 600")


async def check_postgres(url: str) -> None:
    import psycopg

    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("DROP TABLE IF EXISTS fde_check")
        conn.execute("CREATE TABLE fde_check (id int NOT NULL, note jsonb)")
        conn.execute("INSERT INTO fde_check SELECT i, '{\"a\": 1}' FROM generate_series(1, 3) i")
        conn.execute(
            "CREATE OR REPLACE FUNCTION fde_wipe() RETURNS int LANGUAGE sql AS 'DELETE FROM fde_check; SELECT 1'"
        )
    # This login owns the table, so only the server stands in the way of a change.
    async with Client(build_server({"database": {"url": url, "max_rows": 2, "timeout_seconds": 1}})) as client:
        assert ["public.fde_check", "BASE TABLE"] in (await client.call_tool("list_tables")).data["rows"]
        columns = (await client.call_tool("describe_table", {"table": "public.fde_check"})).structured_content["result"]
        assert columns[0] == {"column": "id", "type": "integer", "nullable": False}, columns
        assert await query(client, "SELECT * FROM fde_check WHERE note::text LIKE '%a%' ORDER BY id;") == {
            "columns": ["id", "note"], "rows": [[1, '{"a": 1}'], [2, '{"a": 1}']], "more_rows_exist": True,
        }
        for sql in (
            "DELETE FROM fde_check",
            "DROP TABLE fde_check",
            "SELECT 1; COMMIT; DROP TABLE fde_check",
            "COMMIT",
            "SET TRANSACTION READ WRITE",
            "WITH d AS (DELETE FROM fde_check RETURNING id) SELECT * FROM d",
            "SELECT fde_wipe()",
            "SELECT set_config('transaction_read_only', 'off', false), fde_wipe()",
            "COPY fde_check TO PROGRAM 'cat'",
        ):
            await refused(client, "run_query", {"sql": sql}, "PostgreSQL:")
        # A setting changed by one query must not weaken the next one.
        await query(client, "SELECT set_config('default_transaction_read_only', 'off', false)")
        await refused(client, "run_query", {"sql": "SELECT fde_wipe()"}, "read-only transaction")
        await refused(client, "run_query", {"sql": "SELECT pg_sleep(5)"}, "statement timeout")
        assert (await query(client, "SELECT count(*) FROM fde_check"))["rows"] == [[3]]


async def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        await check_sqlite(Path(tmp))
        await check_api(Path(tmp))
    cannot_start({}, "section")
    cannot_start({"databse": {}}, "section")
    cannot_start({"database": {"url": "mysql://x/y"}}, "must start with")
    cannot_start({"database": {"url": "postgresql://me:pw@db/x"}}, ".pgpass")
    if os.environ.get("FDE_TEST_PG_URL"):
        await check_postgres(os.environ["FDE_TEST_PG_URL"])


asyncio.run(main())
print("ok")
