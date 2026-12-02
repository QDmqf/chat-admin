from fastapi import APIRouter, Depends
from ..config import settings
from ..auth import AgentPrincipal, get_principal


router = APIRouter(prefix="/api/agent-learn", tags=["agent"])

@router.get("/health")
async def health():
  return {"status": "ok", "mode": "mock", "engine": "mock"}

@router.get("/meta")
async def getMeta(principal: AgentPrincipal = Depends(get_principal)):
  return {
        "mode": "mock", "engine": "mock", "model": "mock",
        "user": {
            "id": principal.id,
            "name": principal.display_name,
            "username": principal.username,
        },
        "tools": [],
        "repo": "https://github.com/QDmqf/chat-admin.git",
        "maxToolRounds": 4,
    }