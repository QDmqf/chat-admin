"""可选真实 MySQL 验证：只创建临时命名锁，不创建或修改业务表。"""

import asyncio
import os
import sys
import unittest
from uuid import uuid4

from app.db import Database


@unittest.skipUnless(os.environ.get("AGENT_TEST_MYSQL_LOCKS") == "1", "需显式启用本地 MySQL 锁验证")
class MySQLLockTests(unittest.IsolatedAsyncioTestCase):
    async def test_lock_is_shared_across_processes_and_released(self):
        key = f"agent:test:{uuid4()}"
        # 子进程使用同一配置，但没有父进程的内存对象与数据库连接。
        code = '''
import asyncio
import sys
from app.db import Database
async def main():
    async with Database().named_lock(sys.argv[1]) as acquired:
        print(int(acquired))
asyncio.run(main())
'''

        async def child_acquires():
            process = await asyncio.create_subprocess_exec(
                sys.executable, "-c", code, key,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=20)
            except BaseException:
                process.kill()
                await process.wait()
                raise
            self.assertEqual(process.returncode, 0, stderr.decode())
            return stdout.decode().strip()

        async with Database().named_lock(key) as acquired:
            self.assertTrue(acquired)
            self.assertEqual(await child_acquires(), "0")
        self.assertEqual(await child_acquires(), "1")

    async def test_cancelled_task_releases_real_lock(self):
        key = f"agent:test:{uuid4()}"
        started = asyncio.Event()

        async def holder():
            async with Database().named_lock(key) as acquired:
                self.assertTrue(acquired)
                started.set()
                await asyncio.Event().wait()

        task = asyncio.create_task(holder())
        try:
            await asyncio.wait_for(started.wait(), timeout=20)
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        async with Database().named_lock(key) as acquired:
            self.assertTrue(acquired)

    async def test_many_independent_locks_do_not_consume_business_pool(self):
        database = Database()
        prefix = f"agent:test:{uuid4()}"
        async def acquire(index):
            async with database.named_lock(f"{prefix}:{index}") as acquired:
                self.assertTrue(acquired)
                # 让多于业务池上限 8 的连接同时持锁。
                await asyncio.sleep(0.05)
        await asyncio.wait_for(asyncio.gather(*(acquire(i) for i in range(12))), timeout=20)
        self.assertIsNone(database._pool)


if __name__ == "__main__":
    unittest.main()
