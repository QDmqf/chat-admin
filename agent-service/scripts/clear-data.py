"""清空 Agent 会话、消息、工具调用与待确认动作。

只操作 agent_* 表，不影响 Express 的业务表；用于演示结束后恢复干净状态。
"""

import asyncio
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db import db  # noqa: E402

TABLES = (
    "agent_pending_actions",
    "agent_tool_calls",
    "agent_messages",
    "agent_conversations",
)


async def main() -> None:
    await db.connect(init_schema=False)
    try:
        await db.execute("SET FOREIGN_KEY_CHECKS = 0")
        for table in TABLES:
            await db.execute(f"TRUNCATE TABLE {table}")
        await db.execute("SET FOREIGN_KEY_CHECKS = 1")
        print("Agent 测试数据已清空：" + ", ".join(TABLES))
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())
