from dataclasses import dataclass
from typing import Any, Dict, Optional, Set

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .express_client import UpstreamError, express

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AgentPrincipal:
    id: int
    username: str
    display_name: str
    token: str
    permissions: Set[str]

    def has(self, permission: str) -> bool:
        return "*:*:*" in self.permissions or "*" in self.permissions or permission in self.permissions


def _permission_set(profile: Dict[str, Any]) -> Set[str]:
    values = profile.get("permissions") or []
    if not isinstance(values, list):
        return set()
    return {str(value) for value in values}


async def get_principal(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
) -> AgentPrincipal:
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise HTTPException(status_code=401, detail="缺少登录凭证，请重新登录")
    token = credentials.credentials
    trace_id = request.headers.get("X-Request-Id", "")
    try:
        profile = await express.profile(token, trace_id=trace_id)
    except UpstreamError as exc:
        raise HTTPException(status_code=exc.status if exc.status in (401, 403) else 502, detail=exc.message)
    user_id = profile.get("id")
    if user_id is None:
        raise HTTPException(status_code=502, detail="无法读取当前用户信息")
    try:
        user_id_int = int(user_id)
    except (TypeError, ValueError):
        raise HTTPException(status_code=502, detail="当前用户信息格式异常")
    permissions = _permission_set(profile)
    principal = AgentPrincipal(
        id=user_id_int,
        username=str(profile.get("username") or ""),
        display_name=str(profile.get("name") or profile.get("displayName") or profile.get("username") or ""),
        token=token,
        permissions=permissions,
    )
    if not principal.has("agent:use"):
        raise HTTPException(status_code=403, detail="当前账号没有智能助手使用权限")
    return principal


def require_permission(permission: str):
    async def dependency(principal: AgentPrincipal = Depends(get_principal)) -> AgentPrincipal:
        if not principal.has(permission):
            raise HTTPException(status_code=403, detail=f"缺少权限：{permission}")
        return principal

    return dependency
