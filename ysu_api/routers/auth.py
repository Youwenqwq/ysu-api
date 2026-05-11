"""CAS 认证路由。"""

from __future__ import annotations

import base64
import logging

from fastapi import APIRouter, Depends, Header

from ysu_sdk.cas.client import CASClient
from ysu_sdk.cas.credential import CASCredential
from ysu_sdk.cas.exceptions import CASProtocolError, MFARequiredError, NeedCaptchaError
from ysu_sdk.cas.types import MFAChallenge

from ysu_api.deps import get_cas_client
from ysu_api.models import (
    CaptchaRequest,
    CaptchaResponse,
    LoginRequest,
    LoginResponse,
    MFAChallengeResponse,
    MFARequestCodeRequest,
    MFASubmitRequest,
    StatusResponse,
    Step1Request,
    Step1Response,
)

logger = logging.getLogger("ysu_api.auth")
router = APIRouter(tags=["auth"])


def _credential_to_b64(cas: CASClient) -> str:
    """将当前 CASClient 的凭据编码为 Base64 JSON。"""
    return base64.b64encode(cas.credential().to_json().encode()).decode()


def _b64_to_credential(b64: str) -> CASCredential:
    """将 Base64 JSON 解码为 CASCredential。"""
    decoded = base64.b64decode(b64).decode("utf-8")
    return CASCredential.from_json(decoded)


@router.post("/captcha", response_model=CaptchaResponse)
def fetch_captcha(payload: CaptchaRequest) -> CaptchaResponse:
    """获取图形验证码。若服务端需要则返回 PNG 图片的 Base64。"""
    cas = CASClient()
    challenge = cas.fetch_captcha(payload.username)
    if challenge is None:
        return CaptchaResponse(needed=False)

    image_b64 = base64.b64encode(challenge.image_png).decode()
    return CaptchaResponse(needed=True, image_base64=image_b64)


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest) -> LoginResponse:
    """一次性完成登录。

    若服务端需要验证码但未提供，返回 403 ``NEED_CAPTCHA``。
    若需要 MFA 但未提供，返回 403 ``MFA_REQUIRED``。
    """
    cas = CASClient()

    challenge = cas.fetch_captcha(payload.username)
    if challenge is not None and not payload.captcha:
        raise NeedCaptchaError("server requires a captcha")

    step1 = cas.login_step1(payload.username, payload.password, captcha=payload.captcha)

    if step1.authenticated:
        return LoginResponse(credential=_credential_to_b64(cas))

    if step1.needs_mfa:
        mfa_code = payload.mfa_code.strip()
        if not mfa_code:
            raise MFARequiredError("server requires MFA but no code was provided")
        mfa_challenge = cas.request_mfa_code(payload.username, method=payload.mfa_method)
        cas.submit_mfa_code(mfa_challenge, mfa_code)
        return LoginResponse(credential=_credential_to_b64(cas))

    raise CASProtocolError("login did not produce a recognizable result")


@router.post("/login/step1", response_model=Step1Response)
def login_step1(payload: Step1Request) -> Step1Response:
    """第一重登录：提交用户名/密码（+ 验证码）。

    返回是否已认证或需要继续 MFA。若 ``needs_mfa=True``，
    ``credential`` 字段包含当前 session 凭据，需在后续 MFA 请求中回传。
    """
    cas = CASClient()
    result = cas.login_step1(
        payload.username, payload.password, captcha=payload.captcha or None
    )

    credential_b64 = (
        _credential_to_b64(cas) if (result.authenticated or result.needs_mfa) else None
    )
    return Step1Response(
        authenticated=result.authenticated,
        needs_mfa=result.needs_mfa,
        username=result.username,
        credential=credential_b64,
    )


@router.post("/login/mfa/request", response_model=MFAChallengeResponse)
def request_mfa_code(
    payload: MFARequestCodeRequest,
    credential_header: str = Header(..., alias="X-CAS-Credential"),
) -> MFAChallengeResponse:
    """请求服务端发送 MFA 验证码。

    **前置条件**：先调用 ``/auth/login/step1``，在 ``needs_mfa=True`` 时获取
    ``credential``，通过 ``X-CAS-Credential`` Header 传入。
    """
    credential = _b64_to_credential(credential_header)
    cas = CASClient(credential=credential)
    challenge = cas.request_mfa_code(payload.username, method=payload.method)
    return MFAChallengeResponse(
        method=challenge.method,
        method_code=challenge.method_code,
        mobile_hint=challenge.mobile_hint,
        username=challenge.username,
    )


@router.post("/login/mfa/submit", response_model=LoginResponse)
def submit_mfa_code(
    payload: MFASubmitRequest,
    credential_header: str = Header(..., alias="X-CAS-Credential"),
) -> LoginResponse:
    """提交 MFA 验证码完成登录。

    **前置条件**：先调用 ``/auth/login/mfa/request`` 获取验证码，
    并将 ``/auth/login/step1`` 返回的 ``credential`` 通过 Header 传入。
    """
    credential = _b64_to_credential(credential_header)
    cas = CASClient(credential=credential)
    challenge = MFAChallenge(
        method=payload.method,
        method_code=payload.method_code,
        mobile_hint="",
        username=payload.username,
    )
    cas.submit_mfa_code(challenge, payload.code)
    return LoginResponse(credential=_credential_to_b64(cas))


@router.get("/status", response_model=StatusResponse)
def auth_status(cas: CASClient = Depends(get_cas_client)) -> StatusResponse:
    """检查当前凭据是否仍有效。"""
    return StatusResponse(authenticated=cas.is_authenticated())
