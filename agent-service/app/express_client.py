# Python 调用现有 Express 后端的统一入口，类似前端的 API 请求封装。
# 工具只调用 list_orders 等有业务含义的方法；_request 统一添加 JWT、超时、解包和异常转换。
# 新手阅读配套：docs/agent/python-reading.md 与 backend-walkthrough.md。

from typing import Any, Dict, List, Optional

import httpx

from .config import settings


# 携带上游 HTTP 状态、可读消息和原始详情的异常类型。
# 工具、鉴权和接口层会在不同位置捕获它，不要把它与 HTTPException 当成同一种对象。
class UpstreamError(Exception):
    def __init__(self, status: int, message: str, details: Any = None) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.details = details


class ExpressClient:
    """Thin client around the existing Express business API."""

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(settings.request_timeout_seconds),
        )

    def _url(self, path: str) -> str:
        return f"{settings.express_api_base.rstrip('/')}/{path.lstrip('/')}"

    async def close(self) -> None:
        await self._client.aclose()

    # 所有业务请求都经过这里：拼地址 → 携带当前用户 JWT → 等待 HTTP → 解析 JSON。
    # 网络错误/超时转为 UpstreamError；Express 的 {code,message,data} 在此解包成 data。
    async def _request(
        self,
        method: str,
        path: str,
        token: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        body: Optional[Dict[str, Any]] = None,
        trace_id: str = "",
    ) -> Any:
        # 始终转发当前用户 JWT，让 Express 再次做 RBAC；trace ID 串起工具和业务日志。
        headers = {"Authorization": f"Bearer {token}"}
        if trace_id:
            headers["X-Request-Id"] = trace_id[:64]
        try:
            response = await self._client.request(
                method,
                self._url(path),
                params=params,
                json=body,
                headers=headers,
            )
        except httpx.TimeoutException as exc:
            raise UpstreamError(504, "业务接口响应超时，请稍后重试", str(exc)) from exc
        except httpx.HTTPError as exc:
            raise UpstreamError(503, "无法连接 Express 业务服务，请确认服务已启动", str(exc)) from exc

        try:
            payload = response.json()
        except ValueError:
            payload = None

        # Express 常规返回 {code, message, data}；成功时在此解包，工具只处理业务字段。
        code = payload.get("code") if isinstance(payload, dict) else None
        if response.status_code == 401 or code == 401:
            raise UpstreamError(401, "登录状态已失效，请重新登录", payload)
        if response.status_code >= 400 or code not in (200, None):
            message = "业务接口调用失败"
            if isinstance(payload, dict) and payload.get("message"):
                message = str(payload["message"])
            raise UpstreamError(response.status_code, message, payload)
        if isinstance(payload, dict) and "data" in payload:
            return payload["data"]
        return payload

    # 请求 /auth/profile，鉴权依赖使用它验证当前登录态并取得用户权限。
    async def profile(self, token: str, trace_id: str = "") -> Dict[str, Any]:
        data = await self._request("GET", "/auth/profile", token, trace_id=trace_id)
        return data if isinstance(data, dict) else {}

    async def health(self) -> Dict[str, Any]:
        try:
            response = await self._client.get(self._url("/health"))
            return {"status": "up" if response.status_code == 200 else "down"}
        except httpx.HTTPError:
            return {"status": "down"}

    async def list_users(self, token: str, params: Dict[str, Any], trace_id: str = "") -> Dict[str, Any]:
        return await self._request("GET", "/system/users", token, params=params, trace_id=trace_id)

    async def get_user(self, token: str, user_id: int, trace_id: str = "") -> Dict[str, Any]:
        return await self._request("GET", f"/system/users/{user_id}", token, trace_id=trace_id)

    async def list_orders(self, token: str, params: Dict[str, Any], trace_id: str = "") -> Dict[str, Any]:
        return await self._request("GET", "/business/orders", token, params=params, trace_id=trace_id)

    async def get_order(self, token: str, order_id: int, trace_id: str = "") -> Dict[str, Any]:
        return await self._request("GET", f"/business/orders/{order_id}", token, trace_id=trace_id)

    # 仅发送 POST 业务请求；字段校验与数据库事务在 Express 的订单路由。
    # 正常聊天工具不会直接调用此方法，只有人工确认后的动作分发才会调用。
    async def create_order(self, token: str, payload: Dict[str, Any], trace_id: str = "") -> Dict[str, Any]:
        return await self._request(
            "POST", "/business/orders", token, body=payload, trace_id=trace_id
        )

    async def update_order(
        self, token: str, order_id: int, payload: Dict[str, Any], trace_id: str = ""
    ) -> Dict[str, Any]:
        return await self._request(
            "PUT", f"/business/orders/{order_id}", token, body=payload, trace_id=trace_id
        )

    async def list_roles(self, token: str, trace_id: str = "") -> List[Dict[str, Any]]:
        data = await self._request("GET", "/system/roles", token, trace_id=trace_id)
        return data if isinstance(data, list) else []

    async def create_role(self, token: str, payload: Dict[str, Any], trace_id: str = "") -> Dict[str, Any]:
        return await self._request(
            "POST", "/system/roles", token, body=payload, trace_id=trace_id
        )

    # 发送 PUT 替换角色完整权限集合；permissions 空列表意味着请求清空权限。
    async def set_role_permissions(
        self, token: str, role_id: int, permissions: List[str], trace_id: str = ""
    ) -> Any:
        return await self._request(
            "PUT",
            f"/system/roles/{role_id}/permissions",
            token,
            body={"permissions": permissions},
            trace_id=trace_id,
        )

    async def permission_tree(self, token: str, trace_id: str = "") -> List[Dict[str, Any]]:
        data = await self._request("GET", "/system/permissions", token, trace_id=trace_id)
        return data if isinstance(data, list) else []

    async def operation_logs(
        self, token: str, params: Dict[str, Any], trace_id: str = ""
    ) -> Dict[str, Any]:
        return await self._request(
            "GET", "/monitor/operation-logs", token, params=params, trace_id=trace_id
        )

    async def error_logs(self, token: str, params: Dict[str, Any], trace_id: str = "") -> Dict[str, Any]:
        return await self._request(
            "GET", "/monitor/error-logs", token, params=params, trace_id=trace_id
        )

    async def login_logs(self, token: str, params: Dict[str, Any], trace_id: str = "") -> Dict[str, Any]:
        return await self._request(
            "GET", "/monitor/login-logs", token, params=params, trace_id=trace_id
        )


express = ExpressClient()
