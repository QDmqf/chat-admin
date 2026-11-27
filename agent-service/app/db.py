import json
import warnings
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

import aiomysql
from aiomysql.cursors import DictCursor

from .config import settings


def split_sql(script: str) -> List[str]:
    """Split a simple MySQL schema file into executable statements."""
    lines = []
    for line in script.splitlines():
        stripped = line.strip()
        if stripped.startswith("--") or not stripped:
            continue
        lines.append(line)
    return [part.strip() for part in "\n".join(lines).split(";") if part.strip()]


class Database:
    def __init__(self) -> None:
        self._pool: Optional[aiomysql.Pool] = None

    async def connect(self, init_schema: bool = True) -> None:
        if self._pool is not None:
            return
        self._pool = await aiomysql.create_pool(
            host=settings.db_host,
            port=settings.db_port,
            user=settings.db_user,
            password=settings.db_password,
            db=settings.db_name,
            minsize=1,
            maxsize=8,
            autocommit=True,
            charset="utf8mb4",
            cursorclass=DictCursor,
            init_command="SET time_zone = '+08:00'",
        )
        if init_schema:
            await self.init_schema()

    async def init_schema(self) -> None:
        schema_path = Path(__file__).resolve().parent.parent / "sql" / "schema.sql"
        statements = split_sql(schema_path.read_text(encoding="utf-8"))
        async with self.acquire() as conn:
            async with conn.cursor() as cursor:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    for statement in statements:
                        await cursor.execute(statement)

    def acquire(self) -> Any:
        if self._pool is None:
            raise RuntimeError("Agent database is not connected")
        return self._pool.acquire()

    async def fetchone(self, sql: str, params: Optional[Iterable[Any]] = None) -> Optional[Dict[str, Any]]:
        async with self.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.execute(sql, tuple(params or ()))
                return await cursor.fetchone()

    async def fetchall(self, sql: str, params: Optional[Iterable[Any]] = None) -> List[Dict[str, Any]]:
        async with self.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.execute(sql, tuple(params or ()))
                return list(await cursor.fetchall())

    async def execute(self, sql: str, params: Optional[Iterable[Any]] = None) -> Dict[str, int]:
        async with self.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.execute(sql, tuple(params or ()))
                return {"lastrowid": int(cursor.lastrowid or 0), "rowcount": int(cursor.rowcount or 0)}

    async def close(self) -> None:
        if self._pool is not None:
            self._pool.close()
            await self._pool.wait_closed()
            self._pool = None


def json_load(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return value


db = Database()
