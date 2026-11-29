"""动作竞争回归：共享锁服务器替身与实际确认/取消业务分发，不请求外部接口。"""

import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from app import actions, store, tools
from app.auth import AgentPrincipal
from app.db import Database
from app.express_client import UpstreamError
from app.tools import ToolError


class LockServer:
    """模拟 MySQL 的连接级命名锁，多个 Database 实例共享同一服务器。"""

    def __init__(self):
        self.owners = {}
        self.connections = []
        self.release_error = False
        self.acquire_error = False
        self.acquire_result = 1

    async def connect(self, **kwargs):
        connection = LockConnection(self)
        self.connections.append(connection)
        return connection


class LockConnection:
    def __init__(self, server):
        self.server = server
        self.closed = False

    def cursor(self):
        return LockCursor(self)

    def close(self):
        self.closed = True
        for name, owner in list(self.server.owners.items()):
            if owner is self:
                del self.server.owners[name]


class LockCursor:
    def __init__(self, connection):
        self.connection = connection
        self.result = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def execute(self, sql, params):
        server = self.connection.server
        name = params[0]
        if "GET_LOCK" in sql:
            if server.acquire_error:
                raise RuntimeError("lock query failed")
            if server.acquire_result is None:
                self.result = {"acquired": None}
            elif name in server.owners:
                self.result = {"acquired": 0}
            else:
                server.owners[name] = self.connection
                self.result = {"acquired": 1}
        elif "RELEASE_LOCK" in sql:
            if server.release_error:
                raise RuntimeError("release failed")
            if server.owners.get(name) is not self.connection:
                raise AssertionError("release must use the acquiring connection")
            del server.owners[name]
        else:
            raise AssertionError(sql)

    async def fetchone(self):
        return self.result


class ActionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.server = LockServer()
        self.database = Database()
        self.second_database = Database()
        self.principal = AgentPrincipal(7, "tester", "测试用户", "test-token", {"business:order:add"})
        self.action = {
            "id": 1, "userId": 7, "conversationId": 10, "type": "create_order",
            "title": "测试订单", "status": "pending", "payload": {"customer": "测试客户"},
        }
        self.started = asyncio.Event()
        self.finish = asyncio.Event()
        self.writes = 0
        self.business_error = None

        async def get_action(action_id, user_id):
            if action_id != self.action["id"] or user_id != self.action["userId"]:
                return None
            return dict(self.action)

        async def update_status(action_id, user_id, status, result=None, error_message=""):
            self.action.update(status=status, result=result, errorMessage=error_message)
            return dict(self.action)

        async def create_order(*args):
            self.writes += 1
            self.started.set()
            await self.finish.wait()
            if self.business_error:
                raise self.business_error
            return {"orderNo": "TEST-1"}

        self.messages = AsyncMock()
        self.status_update = AsyncMock(side_effect=update_status)
        patches = [
            patch("app.db.aiomysql.connect", side_effect=self.server.connect),
            patch.object(actions, "db", self.database),
            patch.object(actions, "get_action", side_effect=get_action),
            patch.object(store, "get_action", side_effect=get_action),
            patch.object(actions, "update_action_status", self.status_update),
            patch.object(store, "update_action_status", self.status_update),
            patch.object(actions, "add_message", self.messages),
            patch.object(tools.express, "create_order", side_effect=create_order),
        ]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)

    async def begin_confirm(self):
        task = asyncio.create_task(actions.confirm_action(1, self.principal, "trace-1"))
        self.addAsyncCleanup(self.finish_task, task)
        await asyncio.wait_for(self.started.wait(), timeout=1)
        return task

    async def finish_task(self, task):
        self.finish.set()
        await asyncio.gather(task, return_exceptions=True)

    async def test_concurrent_confirm_calls_business_once(self):
        first = await self.begin_confirm()
        # 模拟另一 worker 使用独立 Database 对象，但连接同一 MySQL 服务器。
        with patch.object(actions, "db", self.second_database):
            with self.assertRaisesRegex(ToolError, "正在处理"):
                await asyncio.wait_for(actions.confirm_action(1, self.principal, "trace-2"), timeout=0.2)
        self.finish.set()
        result = await first
        self.assertEqual(result["status"], "confirmed")
        self.assertEqual(self.writes, 1)
        self.assertEqual(self.messages.await_count, 1)
        self.assertFalse(self.server.owners)

    async def test_cancel_cannot_overwrite_inflight_confirm(self):
        first = await self.begin_confirm()
        with self.assertRaisesRegex(ToolError, "正在处理"):
            await actions.cancel_action(1, self.principal)
        self.assertEqual(self.action["status"], "pending")
        self.finish.set()
        await first
        self.assertEqual(self.action["status"], "confirmed")
        self.assertEqual(self.writes, 1)

    async def test_confirm_cannot_execute_after_cancel(self):
        result = await actions.cancel_action(1, self.principal)
        self.assertEqual(result["status"], "cancelled")
        with self.assertRaises(ToolError):
            await actions.confirm_action(1, self.principal, "trace")
        self.assertEqual(self.writes, 0)

    async def test_confirm_cannot_race_with_inflight_cancel(self):
        cancellation_started = asyncio.Event()
        allow_cancellation = asyncio.Event()
        original_update = self.status_update.side_effect

        async def blocked_update(*args, **kwargs):
            cancellation_started.set()
            await allow_cancellation.wait()
            return await original_update(*args, **kwargs)

        self.status_update.side_effect = blocked_update
        task = asyncio.create_task(actions.cancel_action(1, self.principal))
        try:
            await asyncio.wait_for(cancellation_started.wait(), timeout=1)
            with self.assertRaisesRegex(ToolError, "正在处理"):
                await asyncio.wait_for(actions.confirm_action(1, self.principal, "trace"), timeout=0.2)
        finally:
            allow_cancellation.set()
            await asyncio.gather(task, return_exceptions=True)
        self.assertEqual(self.action["status"], "cancelled")
        self.assertEqual(self.writes, 0)

    async def test_repeated_confirm_returns_success_without_new_write_or_message(self):
        self.finish.set()
        first = await actions.confirm_action(1, self.principal, "first")
        second = await actions.confirm_action(1, self.principal, "second")
        self.assertEqual(first, second)
        self.assertEqual(self.writes, 1)
        self.assertEqual(self.messages.await_count, 1)

    async def test_upstream_failure_is_saved_and_lock_released(self):
        self.finish.set()
        self.business_error = UpstreamError(400, "字段错误")
        with self.assertRaisesRegex(ToolError, "字段错误"):
            await actions.confirm_action(1, self.principal, "trace")
        self.assertEqual(self.action["status"], "failed")
        self.assertFalse(self.server.owners)
        with self.assertRaises(ToolError):
            await actions.confirm_action(1, self.principal, "retry")
        self.assertEqual(self.writes, 1)

    async def test_cancellation_closes_lock_connection(self):
        first = await self.begin_confirm()
        first.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await first
        self.assertFalse(self.server.owners)
        self.assertTrue(all(item.closed for item in self.server.connections))

    async def test_unexpected_failure_releases_lock(self):
        self.finish.set()
        self.business_error = RuntimeError("unexpected")
        with self.assertRaisesRegex(RuntimeError, "unexpected"):
            await actions.confirm_action(1, self.principal, "trace")
        self.assertFalse(self.server.owners)

    async def test_foreign_action_is_not_executed(self):
        other = AgentPrincipal(8, "other", "其他用户", "token", {"business:order:add"})
        with self.assertRaisesRegex(ToolError, "不存在"):
            await actions.confirm_action(1, other, "trace")
        self.assertEqual(self.writes, 0)
        self.assertFalse(self.server.owners)

    async def test_permission_is_still_required_inside_lock(self):
        no_permission = AgentPrincipal(7, "tester", "测试用户", "token", {"agent:use"})
        with self.assertRaisesRegex(ToolError, "没有执行"):
            await actions.confirm_action(1, no_permission, "trace")
        self.assertEqual(self.writes, 0)
        self.assertFalse(self.server.owners)

    async def test_database_error_does_not_execute_business(self):
        self.server.acquire_error = True
        with self.assertRaisesRegex(RuntimeError, "lock query failed"):
            await actions.confirm_action(1, self.principal, "trace")
        self.assertEqual(self.writes, 0)
        self.assertTrue(all(item.closed for item in self.server.connections))

    async def test_null_lock_result_does_not_execute_business(self):
        self.server.acquire_result = None
        with self.assertRaisesRegex(ToolError, "正在处理"):
            await actions.confirm_action(1, self.principal, "trace")
        self.assertEqual(self.writes, 0)
        self.assertTrue(all(item.closed for item in self.server.connections))

    async def test_release_error_still_closes_connection(self):
        self.server.release_error = True
        self.finish.set()
        with self.assertRaisesRegex(RuntimeError, "release failed"):
            await actions.confirm_action(1, self.principal, "trace")
        self.assertFalse(self.server.owners)
        self.assertTrue(all(item.closed for item in self.server.connections))

    async def test_different_actions_use_independent_locks(self):
        async with self.database.named_lock("agent:action:7:1") as first:
            async with self.second_database.named_lock("agent:action:7:2") as second:
                self.assertTrue(first)
                self.assertTrue(second)
                self.assertEqual(len(self.server.owners), 2)
        self.assertFalse(self.server.owners)


if __name__ == "__main__":
    unittest.main()
