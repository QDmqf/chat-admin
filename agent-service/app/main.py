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
