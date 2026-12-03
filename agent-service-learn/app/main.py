
from contextlib import asynccontextmanager
from fastapi import FastAPI
from .routers.api import router
from .db import db
from .express_client import express

@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.connect()
    try:
        yield
    finally:
        await db.close()
        await express.close()

app = FastAPI(title="Learning Agent", lifespan=lifespan)
app.include_router(router)