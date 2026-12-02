from typing import Any, Dict,List,Optional
import httpx

from .config import settings

class UpstreamError(Exception):
  def __init__(self, status: int, message: str, details: Any = None) -> None:
      super().__init__(message)
      self.status = status
      self.message = message
      self.details = details

class ExpressClient:
  def __init__(self):
    self._client = httpx.AsyncClient(
      timeout=httpx.Timeout(settings.request_timeout_seconds),
    )
  def _url(self, path:str)-> str:
    return f"{settings.express_api_base.rstrip('/')}/{path.lstrip('/')}"

  async def close(self) -> None:
    await self._client.aclose

  async def _request(
      self, 
      method:str,
      path:str,
      token:str,
      *,
      params:Optional[Dict[str,Any]]=None,
      body: Optional[Dict[str, Any]] = None,
      trace_id: str = "",
  ) -> Any:
    headers = {"Authorization": f"Bearer {token}"}
    if trace_id:
      headers["X-Request-Id"] = trace_id[:64]
    try:
      responce = await self._client.request(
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
      payload = responce.json()
    except ValueError:
      payload = None

    code = payload.get("code") if isinstance(payload, dict) else None
    if responce.status_code == 401 or code == 401:
      raise UpstreamError(401, "登录状态已失效，请重新登录", payload)
    if responce.status_code >= 400 or code not in (200, None):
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
  


express = ExpressClient()