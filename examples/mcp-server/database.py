"""Read-only access to a PostgreSQL or SQLite database.

The model writes the SQL, so treat it like input from a stranger. Nothing here
tries to spot bad words in the text, because that is easy to get around. The
database itself is told to refuse changes.
"""
import json
import math
import sqlite3
import time
from abc import ABC, abstractmethod
from contextlib import closing
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

import psycopg
from fastmcp.exceptions import ToolError

MAX_CELL_CHARS = 2_000
MAX_TOTAL_CHARS = 50_000


def _cell(value: Any) -> Any:
    """Makes one value safe to send as JSON and short enough to read."""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        # Some assistants round whole numbers above 2^53, which corrupts IDs.
        return value if abs(value) < 2**53 else str(value)
    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)
    if isinstance(value, (bytes, memoryview)):
        return f"[{len(value)} bytes]"
    text = json.dumps(value, default=str) if isinstance(value, (dict, list)) else str(value)
    if len(text) > MAX_CELL_CHARS:
        return text[:MAX_CELL_CHARS] + f"[Cut: {len(text)} characters]"
    return text


class Database(ABC):
    def __init__(self, max_rows: int, timeout_seconds: float) -> None:
        if max_rows < 1 or timeout_seconds < 1:
            raise ValueError("max_rows and timeout_seconds must be 1 or more.")
        self.max_rows = max_rows
        self.timeout = timeout_seconds

    @abstractmethod
    def _fetch(self, sql: str, limit: int) -> tuple[list[str], list[tuple]]:
        """Runs one query and returns the column names and at most `limit` rows."""

    @abstractmethod
    def list_tables(self) -> dict[str, Any]: ...

    @abstractmethod
    def describe_table(self, table: str) -> list[dict[str, Any]]: ...

    def query(self, sql: str) -> dict[str, Any]:
        columns, found = self._fetch(sql, self.max_rows + 1)
        rows, size = [], 0
        for row in found[: self.max_rows]:
            cells = [_cell(value) for value in row]
            size += len(json.dumps(cells))
            if rows and size > MAX_TOTAL_CHARS:
                break
            rows.append(cells)
        # Say when rows are missing, or the model will think it saw them all.
        return {"columns": columns, "rows": rows, "more_rows_exist": len(rows) < len(found)}


class Postgres(Database):
    def __init__(self, url: str, **limits: Any) -> None:
        super().__init__(**limits)
        try:
            has_password = "password" in psycopg.conninfo.conninfo_to_dict(url)
        except psycopg.ProgrammingError:
            raise ValueError("database.url is not a valid PostgreSQL address.") from None
        if has_password:
            raise ValueError("Take the password out of database.url and put it in ~/.pgpass.")
        self.url = url

    def _run(self, sql: str, params: tuple | None, limit: int | None) -> tuple[list[str], list[tuple]]:
        try:
            # A new connection each time, so nothing one query sets can affect the next.
            with closing(psycopg.connect(self.url, connect_timeout=10, application_name="fde-mcp")) as conn:
                if conn.info.parameter_status("is_superuser") == "on":
                    # A superuser can write files and run programs even in a read-only transaction.
                    raise ToolError("Refused: this login is a superuser. Use a read-only login.")
                conn.read_only = True
                conn.execute(f"SET LOCAL statement_timeout = {int(self.timeout * 1000)}")
                if limit is None:
                    cursor = conn.execute(sql, params)
                    return [c.name for c in cursor.description], cursor.fetchall()
                # A named cursor accepts a single SELECT and nothing else, and
                # it does not pull the whole result into memory.
                with conn.cursor(name="fde") as cursor:
                    cursor.execute(sql)
                    return [c.name for c in cursor.description], cursor.fetchmany(limit)
        except psycopg.Error as error:
            raise ToolError(f"PostgreSQL: {error.diag.message_primary or error}") from None

    def _fetch(self, sql: str, limit: int) -> tuple[list[str], list[tuple]]:
        return self._run(sql.strip().rstrip(";"), None, limit)

    def list_tables(self) -> dict[str, Any]:
        return self.query(
            "SELECT table_schema || '.' || table_name AS name, table_type AS type"
            " FROM information_schema.tables"
            " WHERE table_schema NOT IN ('pg_catalog', 'information_schema') ORDER BY 1"
        )

    def describe_table(self, table: str) -> list[dict[str, Any]]:
        schema, _, name = table.rpartition(".")
        _, rows = self._run(
            "SELECT column_name, data_type, is_nullable = 'YES' FROM information_schema.columns"
            " WHERE table_schema = %s AND table_name = %s ORDER BY ordinal_position",
            (schema or "public", name),
            None,
        )
        return [{"column": c, "type": t, "nullable": n} for c, t, n in rows]


class SQLite(Database):
    ALLOWED = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}

    def __init__(self, path: str, **limits: Any) -> None:
        super().__init__(**limits)
        self.path = Path(path)
        if not self.path.is_file():
            raise ValueError(f"No SQLite file at {path}")

    def _run(self, sql: str, params: tuple, limit: int | None, *, trusted: bool) -> tuple[list[str], list[tuple]]:
        try:
            with closing(sqlite3.connect(f"{self.path.resolve().as_uri()}?mode=ro", uri=True)) as conn:
                deadline = time.monotonic() + self.timeout
                conn.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
                conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 10_000_000)
                if not trusted:
                    # mode=ro protects this file only. This also stops ATTACH, which can open others.
                    conn.set_authorizer(
                        lambda action, *_: sqlite3.SQLITE_OK if action in self.ALLOWED else sqlite3.SQLITE_DENY
                    )
                cursor = conn.execute(sql, params)
                rows = cursor.fetchall() if limit is None else cursor.fetchmany(limit)
                return [c[0] for c in cursor.description or []], rows
        except (sqlite3.Error, sqlite3.Warning) as error:
            reason = "the query took too long" if str(error) == "interrupted" else error
            raise ToolError(f"SQLite: {reason}") from None

    def _fetch(self, sql: str, limit: int) -> tuple[list[str], list[tuple]]:
        return self._run(sql, (), limit, trusted=False)

    def list_tables(self) -> dict[str, Any]:
        return self.query(
            "SELECT name, type FROM sqlite_master"
            " WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%' ORDER BY 1"
        )

    def describe_table(self, table: str) -> list[dict[str, Any]]:
        _, rows = self._run(
            'SELECT name, type, NOT "notnull" FROM pragma_table_info(?)', (table,), None, trusted=True
        )
        return [{"column": c, "type": t, "nullable": bool(n)} for c, t, n in rows]


def open_database(url: str, max_rows: int = 200, timeout_seconds: float = 15) -> Database:
    limits = {"max_rows": max_rows, "timeout_seconds": timeout_seconds}
    scheme = urlsplit(url).scheme
    if scheme == "sqlite":
        return SQLite(unquote(urlsplit(url).path).removeprefix("/"), **limits)
    if scheme in ("postgresql", "postgres"):
        return Postgres(url, **limits)
    raise ValueError("database.url must start with postgresql:// or sqlite:///")
