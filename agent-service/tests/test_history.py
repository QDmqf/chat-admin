"""历史窗口回归测试：使用内存 SQL 数据，不连接业务数据库或模型 API。"""

import sqlite3
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app import orchestrator, store
from app.auth import AgentPrincipal
from app.langchain_agent import _history_messages
from app.llm import Completion


class MemoryDatabase:
    """执行生产查询；仅将 MySQL 参数占位符转为 SQLite 格式。"""

    def __init__(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.execute(
            """CREATE TABLE agent_messages (
                id INTEGER PRIMARY KEY,
                conversation_id INTEGER,
                role TEXT,
                content TEXT,
                metadata TEXT,
                created_at TEXT
            )"""
        )

    def insert(self, message_id, conversation_id=1, content=None):
        self.connection.execute(
            "INSERT INTO agent_messages VALUES (?, ?, ?, ?, ?, ?)",
            (
                message_id,
                conversation_id,
                "user" if message_id % 2 else "assistant",
                content if content is not None else f"消息 {message_id}",
                "{}",
                "2026-11-29 12:00:00",
            ),
        )

    async def fetchall(self, sql, params):
        return [dict(row) for row in self.connection.execute(sql.replace("%s", "?"), params)]


class HistoryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.database = MemoryDatabase()
        self.database_patch = patch.object(store, "db", self.database)
        self.database_patch.start()
        self.addCleanup(self.database_patch.stop)
        self.addCleanup(self.database.connection.close)

    def populate(self, count):
        for message_id in range(1, count + 1):
            self.database.insert(message_id)

    async def test_long_conversation_uses_latest_twenty_in_chronological_order(self):
        self.populate(43)
        messages = await store.list_messages(1, limit=20, recent=True)
        self.assertEqual([item["id"] for item in messages], list(range(24, 44)))
        self.assertEqual(messages[-1]["content"], "消息 43")

    async def test_default_detail_keeps_original_first_hundred(self):
        self.populate(105)
        messages = await store.list_messages(1)
        self.assertEqual([item["id"] for item in messages], list(range(1, 101)))

    async def test_short_conversation_preserves_all_messages(self):
        self.populate(5)
        messages = await store.list_messages(1, limit=20, recent=True)
        self.assertEqual([item["id"] for item in messages], [1, 2, 3, 4, 5])

    async def test_empty_conversation(self):
        self.assertEqual(await store.list_messages(1, recent=True), [])

    async def test_window_does_not_include_another_conversation(self):
        self.populate(5)
        self.database.insert(1000, conversation_id=2)
        messages = await store.list_messages(1, limit=2, recent=True)
        self.assertEqual([item["id"] for item in messages], [4, 5])

    async def test_single_message_window_keeps_current_question(self):
        self.populate(43)
        messages = await store.list_messages(1, limit=1, recent=True)
        self.assertEqual([item["id"] for item in messages], [43])
        self.assertEqual(_history_messages(messages, "消息 43"), [])

    async def test_langchain_current_question_is_removed_only_from_history(self):
        self.populate(43)
        messages = await store.list_messages(1, limit=20, recent=True)
        history = _history_messages(messages, "消息 43")
        self.assertEqual([item.content for item in history], [f"消息 {i}" for i in range(24, 43)])
        # 转换历史不能原地删除调用方的当前消息。
        self.assertEqual(messages[-1]["content"], "消息 43")

    async def test_repeated_question_in_previous_turn_remains_in_history(self):
        self.database.insert(1, content="相同问题")
        self.database.insert(2, content="之前的回答")
        self.database.insert(3, content="相同问题")
        messages = await store.list_messages(1, recent=True)
        history = _history_messages(messages, "相同问题")
        self.assertEqual([item.content for item in history], ["相同问题", "之前的回答"])

    async def run_chat(self, real_mode):
        self.populate(42)
        current_question = "最近这次提问"
        principal = AgentPrincipal(1, "tester", "测试用户", "test-token", {"agent:use"})
        conversation = {"id": 1, "title": "长会话"}
        request = SimpleNamespace(headers={}, is_disconnected=AsyncMock(return_value=False))
        captured = {}

        async def save_message(conversation_id, role, content, metadata=None):
            if role == "user":
                self.database.insert(43, conversation_id, content)
            return {"id": 43 if role == "user" else 44}

        async def complete(messages, tools):
            captured["messages"] = messages
            return Completion(content="回答")

        async def model_stream(principal, conversation_id, title, trace_id, message, history, request):
            captured["message"] = message
            captured["history"] = history
            yield {"event": "done", "data": "{}"}

        # 避免实例化真实模型客户端；两个分支都经过实际 stream_chat 与实际历史 SQL。
        with patch.object(orchestrator, "LLMClient", return_value=SimpleNamespace(mode="mock")):
            service = orchestrator.AgentService()
        service.llm = SimpleNamespace(mode="deepseek" if real_mode else "mock", complete=complete)
        if real_mode:
            service.langchain = SimpleNamespace(stream=model_stream)

        with (
            patch.object(orchestrator, "get_conversation", AsyncMock(return_value=conversation)),
            patch.object(orchestrator, "add_message", side_effect=save_message),
            patch.object(orchestrator, "settings", SimpleNamespace(max_history_messages=20, agent_max_tool_rounds=4)),
            patch.object(orchestrator, "tool_definitions", return_value=[]),
        ):
            events = [event async for event in service.stream_chat(principal, 1, current_question, request)]
        self.assertIn("done", [item["event"] for item in events])
        self.assertNotIn("error", [item["event"] for item in events])
        return captured, current_question

    async def test_mock_planner_receives_current_question_after_history_limit(self):
        captured, question = await self.run_chat(real_mode=False)
        messages = captured["messages"][1:]  # 去掉 system prompt。
        self.assertEqual(len(messages), 20)
        self.assertEqual(messages[0]["content"], "消息 24")
        self.assertEqual(messages[-1], {"role": "user", "content": question})

    async def test_langchain_branch_receives_recent_history_and_current_input(self):
        captured, question = await self.run_chat(real_mode=True)
        self.assertEqual(captured["message"], question)
        self.assertEqual([item["id"] for item in captured["history"]], list(range(24, 44)))
        self.assertEqual(len(_history_messages(captured["history"], question)), 19)


if __name__ == "__main__":
    unittest.main()
