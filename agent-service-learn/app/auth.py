# 身份与权限入口。principal 表示本次请求是谁、携带什么令牌、拥有哪些权限。
# Agent 不自己解析/签发 JWT，而是调用现有 Express 的 /auth/profile 取得身份。
# 新手阅读配套：docs/agent/python-reading.md 与 backend-walkthrough.md。

from dataclasses import dataclass
from typing import Any, Dict, Optional, Set

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .express_client import UpstreamError, express

bearer = HTTPBearer(auto_error=False)


# 当前请求的身份快照：复用 Express 返回的用户和权限，Agent 不自行签发登录令牌。
# dataclass 自动生成初始化方法，可按字段创建身份对象。
# frozen=True 禁止直接重新给字段赋值；permissions 本身仍是集合，不等同深度不可变。
@dataclass(frozen=True)
class AgentPrincipal:
    id: int
    username: str
    display_name: str
    token: str
    permissions: Set[str]

    # 返回布尔值：明确拥有该权限，或拥有代码约定的全权限标识时为 True。
    def has(self, permission: str) -> bool:
        return "*:*:*" in self.permissions or "*" in self.permissions or permission in self.permissions


# 将 Express 返回的 permissions 数组转换成去重集合，便于后续用 in 判断。
def _permission_set(profile: Dict[str, Any]) -> Set[str]:
    values = profile.get("permissions") or []
    if not isinstance(values, list):
        return set()
    return {str(value) for value in values}


# FastAPI 的请求依赖函数，不由浏览器直接调用。
# 处理顺序：取 Bearer 令牌 → 调 Express 校验身份 → 规范用户 ID/权限 → 检查 agent:use。
# 任何一步失败都 raise HTTPException，中断后续路由；成功 return AgentPrincipal。
async def get_principal(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
) -> AgentPrincipal:
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise HTTPException(status_code=401, detail="缺少登录凭证，请重新登录")
    token = credentials.credentials
    trace_id = request.headers.get("X-Request-Id", "")
    # 每次请求调用 Express /auth/profile 校验 JWT 和账号状态，并获取最新权限。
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
    # agent:use 只是进入助手的门槛；各工具还要求对应订单、日志或角色权限。
    if not principal.has("agent:use"):
        raise HTTPException(status_code=403, detail="当前账号没有智能助手使用权限")
    return principal


# 返回一个依赖函数，供需要额外权限的接口使用；当前助手路由主要统一依赖 get_principal。
def require_permission(permission: str):
    async def dependency(principal: AgentPrincipal = Depends(get_principal)) -> AgentPrincipal:
        if not principal.has(permission):
            raise HTTPException(status_code=403, detail=f"缺少权限：{permission}")
        return principal

    return dependency
