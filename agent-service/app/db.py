# 最底层 MySQL 访问封装，不包含订单、角色等业务规则。
# fetchone 取一行，fetchall 取多行，execute 执行写操作并返回影响行数/新增 ID。
# 普通 SQL 复用连接池；named_lock 使用独立连接协调多个进程的确认/取消操作。
# 新手阅读配套：docs/agent/python-reading.md 与 backend-walkthrough.md。

import hashlib
import json
import warnings
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator, Dict, Iterable, List, Optional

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

    # 创建可复用的连接池，并在首次启动时创建 Agent 表。
    # _pool 已存在时直接返回，避免重复初始化；minsize/maxsize 是连接数配置。
    async def connect(self, init_schema: bool = True) -> None:
        if self._pool is not None:
            return
        self._pool = await aiomysql.create_pool(
            minsize=1,
            maxsize=8,
            **self._connection_options(),
        )
        if init_schema:
            await self.init_schema()

    # 返回连接所需的关键字参数字典，连接池和独立锁连接复用同一配置。
    # 调用处的 ** 字典会展开为 host=...、port=... 等命名参数。
    def _connection_options(self) -> Dict[str, Any]:
        return {
            "host": settings.db_host,
            "port": settings.db_port,
            "user": settings.db_user,
            "password": settings.db_password,
            "db": settings.db_name,
            # 每条 SQL 自动提交；Agent 与 Express 的写入仍是独立事务。
            "autocommit": True,
            "charset": "utf8mb4",
            "cursorclass": DictCursor,
            "init_command": "SET time_zone = '+08:00'",
        }

    # 输入：业务侧构造的锁键。async with 的 as 变量接收是否获取成功的布尔值。
    # GET_LOCK 的第二个参数 0 表示不等待；多个进程连同一 MySQL 实例时共享互斥状态。
    # finally 即使遇到业务异常也运行；释放 SQL 再失败，最内层 finally 仍关闭连接。
    @asynccontextmanager
    async def named_lock(self, key: str) -> AsyncIterator[bool]:
        """用同一 MySQL 实例上的连接级锁协调多个 Agent 进程；竞争时不等待。"""
        # 加入库名以隔离不同数据库，哈希保证名称长度小于 MySQL 的 64 字符上限。
        digest = hashlib.sha256(f"{settings.db_name}:{key}".encode("utf-8")).hexdigest()
        name = f"chatadmin:{digest[:48]}"
        # 锁使用独立短连接，不能占满业务池后再等待池内连接执行 store 查询。
        # 此连接不会归还连接池，关闭连接也会释放其命名锁，避免异常留下悬挂锁。
        conn = await aiomysql.connect(
            connect_timeout=settings.request_timeout_seconds,
            **self._connection_options(),
        )
        acquired = False
        try:
            async with conn.cursor() as cursor:
                await cursor.execute("SELECT GET_LOCK(%s, 0) AS acquired", (name,))
                row = await cursor.fetchone()
                # DictCursor 返回类似 {"acquired": 1} 的字典；0/None 都不能当成拿锁成功。
                acquired = (row or {}).get("acquired") == 1
            # 把布尔值交给调用方的 as 变量；调用方 with 内部代码运行时，这条连接一直保留。
            yield acquired
        finally:
            try:
                if acquired:
                    # 命名锁绑定连接，必须使用获取锁的原连接释放。
                    async with conn.cursor() as cursor:
                        await cursor.execute("SELECT RELEASE_LOCK(%s)", (name,))
            finally:
                # 取消任务或释放 SQL 失败时也关闭连接，不把仍持锁的连接留在池内。
                conn.close()

    # 启动时执行 CREATE TABLE IF NOT EXISTS，创建 Agent 表；这不是完整的版本迁移机制。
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
        # 返回可用于 async with 的连接获取器；退出 with 时归还池，通常不关闭底层连接。
        return self._pool.acquire()

    # 适用于 SELECT 单条记录，返回字段字典或 None；参数用占位符交给驱动绑定。
    async def fetchone(self, sql: str, params: Optional[Iterable[Any]] = None) -> Optional[Dict[str, Any]]:
        async with self.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.execute(sql, tuple(params or ()))
                return await cursor.fetchone()

    # 适用于 SELECT 列表，返回字典列表；无记录时返回空列表。
    async def fetchall(self, sql: str, params: Optional[Iterable[Any]] = None) -> List[Dict[str, Any]]:
        async with self.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.execute(sql, tuple(params or ()))
                return list(await cursor.fetchall())

    # 适用于 INSERT/UPDATE/DELETE，返回 lastrowid 与 rowcount。
    # lastrowid 常用于读取新建记录，rowcount 可判断是否实际删除到目标记录。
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


# 数据库 JSON 字段可能已经是字典，也可能仍是字符串；统一尝试还原。
# 解析失败时保留原值，不在这里替上层决定如何处理异常数据。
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
