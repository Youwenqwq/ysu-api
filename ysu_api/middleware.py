"""会话旋转中间件：把可能更新过的 CAS / JWXT cookie 通过响应头回传给客户端。

业务请求执行期间，``CASClient.authorize`` 可能给本地 session 注入新版本的
CAS-domain cookie（如 ``happyVoyage``），:class:`ysu_sdk.jwxt.JWXTClient` 也
会得到新的 ``JSESSIONID`` / ``_WEU``。如果不把这些状态回传，客户端持有的
凭据就会过期，下次请求又得走 cold path 调一次 ``cer.ysu.edu.cn``。

工作流程：

1. 路由经过 :func:`ysu_api.deps.get_cas_client` / ``get_jwxt_client`` 时，对应
   客户端实例被挂到 ``request.state``。
2. ``call_next`` 完成后，本中间件从 ``request.state`` 取出客户端，序列化最新
   凭据并写到响应头：

   - ``X-CAS-Credential`` —— Base64(:meth:`CASCredential.to_json`)
   - ``X-JWXT-Session`` —— Base64(:meth:`JWXTSession.to_json`)

3. 客户端拿到响应头后更新本地存储，下次请求带上更新后的凭据，从而维持
   "N 次业务请求 ↔ 0 次 CAS 调用" 的目标。

注意：``/auth/login`` 等直接 ``CASClient()`` 构造、不经过 dependency 的路由
不会写 ``request.state.cas_client``，本中间件对它们是 no-op —— 这些路由通过
``LoginResponse.credential`` 字段返回凭据，与本中间件机制互补。
"""

from __future__ import annotations

import base64
import logging

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from ysu_sdk.cas.client import CASClient
from ysu_sdk.jwxt.client import JWXTClient

logger = logging.getLogger("ysu_api.middleware")


def _encode(payload: str) -> str:
    return base64.b64encode(payload.encode("utf-8")).decode("ascii")


class SessionRotationMiddleware(BaseHTTPMiddleware):
    """业务请求结束后回写最新 CAS / JWXT 凭据到响应头。"""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):  # type: ignore[override]
        response: Response = await call_next(request)

        cas: CASClient | None = getattr(request.state, "cas_client", None)
        if cas is not None:
            try:
                response.headers["X-CAS-Credential"] = _encode(cas.credential().to_json())
            except Exception as exc:  # noqa: BLE001 — 序列化失败不应阻断业务响应
                logger.warning("failed to encode CAS credential for response: %s", exc)

        jwxt: JWXTClient | None = getattr(request.state, "jwxt_client", None)
        if jwxt is not None:
            try:
                snap = jwxt.session_snapshot()
                if not snap.is_empty():
                    response.headers["X-JWXT-Session"] = _encode(snap.to_json())
            except Exception as exc:  # noqa: BLE001
                logger.warning("failed to encode JWXT session for response: %s", exc)

        return response
