"""依赖注入：从 Header 中解析 CAS 凭据 / JWXT 会话并构建客户端实例。

为减少访问 ``cer.ysu.edu.cn`` 的频次，客户端在持有 ``X-CAS-Credential`` 的同时
还会回传 ``X-JWXT-Session``（一组 ``jwxt.ysu.edu.cn`` 域上的 cookie）。

- 有 JWXT 会话：直接挂到 :class:`JWXTClient` 内部 session 上，业务方法的
  ``_ensure_authorized`` 会跳过 CAS 调用（懒回退路径，见 SDK 装饰器
  ``_with_lazy_reauth``）。
- 没有或解码失败：回落到 cold path，由 SDK 在首次 API 调用时自动 ``authorize``。

构造完成的客户端会被挂到 ``request.state`` 上，便于 :mod:`ysu_api.middleware`
在响应阶段读取最新（可能已旋转）的凭据写回响应头。
"""

from __future__ import annotations

import base64
import logging

from fastapi import Depends, Header, HTTPException, Request

from ysu_sdk.cas.client import CASClient
from ysu_sdk.cas.credential import CASCredential
from ysu_sdk.jwxt.client import JWXTClient
from ysu_sdk.jwxt.session import JWXTSession

logger = logging.getLogger("ysu_api.deps")


def get_cas_client(
    request: Request,
    credential_header: str = Header(..., alias="X-CAS-Credential"),
) -> CASClient:
    """从 ``X-CAS-Credential`` Header 解码凭据并构造 :class:`CASClient`。

    Header 值为 Base64 编码的 JSON 字符串（即 :meth:`CASCredential.to_json` 的产出）。
    构造完成的客户端会被挂到 ``request.state.cas_client`` 上。
    """
    try:
        decoded = base64.b64decode(credential_header).decode("utf-8")
        credential = CASCredential.from_json(decoded)
    except Exception as exc:
        logger.warning("failed to decode credential header: %s", exc)
        raise HTTPException(status_code=401, detail="invalid credential format") from exc

    cas = CASClient(credential=credential)
    request.state.cas_client = cas
    return cas


def get_jwxt_client(
    request: Request,
    cas: CASClient = Depends(get_cas_client),
    jwxt_session_header: str | None = Header(None, alias="X-JWXT-Session"),
) -> JWXTClient:
    """基于已有的 :class:`CASClient` 构造 :class:`JWXTClient`。

    若客户端提供了 ``X-JWXT-Session`` Header，则把其中的 jwxt 域 cookie 注入
    本地 session，跳过 CAS ``authorize``；解码失败时降级为冷启动路径，由 SDK
    懒回退装饰器在首次调用时拉取新 ST。
    """
    jwxt_session: JWXTSession | None = None
    if jwxt_session_header:
        try:
            decoded = base64.b64decode(jwxt_session_header).decode("utf-8")
            jwxt_session = JWXTSession.from_json(decoded)
        except Exception as exc:
            # 不致命：解码失败时回落到 cold path，业务方法触发一次重新 authorize。
            logger.warning("failed to decode X-JWXT-Session: %s", exc)
            jwxt_session = None
    else:
        # 没有 jwxt 会话头 = 客户端首次访问业务接口 → SDK 一定会调一次
        # cas.authorize() 拿 ST。打个 INFO 让运维 grep "cold start" 能量化
        # 实际命中 cer.ysu.edu.cn 的频次。
        logger.info("cold start: no X-JWXT-Session, will authorize via CAS")

    jwxt = JWXTClient(cas_client=cas, jwxt_session=jwxt_session)
    request.state.jwxt_client = jwxt
    return jwxt
