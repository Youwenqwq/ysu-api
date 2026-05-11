"""依赖注入：从 Header 中解析 CAS 凭据并构建客户端实例。"""

from __future__ import annotations

import base64
import logging

from fastapi import Depends, Header, HTTPException

from ysu_sdk.cas.client import CASClient
from ysu_sdk.cas.credential import CASCredential
from ysu_sdk.jwxt.client import JWXTClient

logger = logging.getLogger("ysu_api.deps")


def get_cas_client(
    credential_header: str = Header(..., alias="X-CAS-Credential"),
) -> CASClient:
    """从 ``X-CAS-Credential`` Header 解码凭据并构造 :class:`CASClient`。

    Header 值为 Base64 编码的 JSON 字符串（即 :meth:`CASCredential.to_json` 的产出）。
    """
    try:
        decoded = base64.b64decode(credential_header).decode("utf-8")
        credential = CASCredential.from_json(decoded)
    except Exception as exc:
        logger.warning("failed to decode credential header: %s", exc)
        raise HTTPException(status_code=401, detail="invalid credential format") from exc

    return CASClient(credential=credential)


def get_jwxt_client(cas: CASClient = Depends(get_cas_client)) -> JWXTClient:
    """基于已有的 :class:`CASClient` 构造 :class:`JWXTClient`。"""
    return JWXTClient(cas_client=cas)
