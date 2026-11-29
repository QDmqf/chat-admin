# 服务启动入口。Uvicorn 加载本文件的 app，FastAPI 再按 api.py 注册的规则接收请求。
# 阅读顺序：先看 lifespan 的启动/退出，再看 app.include_router 如何挂载接口。
# 新手阅读配套：docs/agent/python-reading.md 与 backend-walkthrough.md。

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import router
from .config import settings
from .db import db
from .express_client import express

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [agent] %(message)s",
)
logger = logging.getLogger("chatadmin.agent")


# FastAPI 生命周期：先建连接池/确保 Agent 表存在，退出时关闭数据库和 HTTP 客户端。
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting ChatAdmin agent sidecar on port %s", settings.agent_port)
    await db.connect()
    logger.info("Agent tables ready; LLM mode=%s", settings.effective_llm_mode)
    try:
        yield
    finally:
        await db.close()
        await express.close()
        logger.info("ChatAdmin agent sidecar stopped")


app = FastAPI(
    title="ChatAdmin Agent API",
    version="1.0.0",
    description="Read-only diagnostics, GitHub code retrieval and human-confirmed write actions.",
    lifespan=lifespan,
)

if settings.cors_origin_list:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(router)
