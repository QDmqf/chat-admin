from fastapi import FastAPI
from .routers import api

app = FastAPI(title="learn agent")

app.include_router(api.router)