"""SDK 异常到 FastAPI HTTPException 的映射。"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ysu_sdk.cas.exceptions import (
    CASError,
    CASProtocolError,
    IPBlockedError,
    LoginFailedError,
    MFAFailedError,
    MFARequiredError,
    NeedCaptchaError,
    NotAuthenticatedError,
)
from ysu_sdk.jwxt.exceptions import JWXTBusinessError, JWXTProtocolError, NotLoggedInError


def _make_response(status_code: int, detail: str, code: str | None = None) -> JSONResponse:
    body: dict[str, str | None] = {"detail": detail}
    if code is not None:
        body["code"] = code
    return JSONResponse(status_code=status_code, content=body)


def register_exception_handlers(app: FastAPI) -> None:
    """在 FastAPI 应用上注册所有 SDK 异常处理器。"""

    @app.exception_handler(NotAuthenticatedError)
    async def _not_authenticated(request: Request, exc: NotAuthenticatedError) -> JSONResponse:
        return _make_response(401, str(exc))

    @app.exception_handler(LoginFailedError)
    async def _login_failed(request: Request, exc: LoginFailedError) -> JSONResponse:
        return _make_response(401, str(exc))

    @app.exception_handler(NeedCaptchaError)
    async def _need_captcha(request: Request, exc: NeedCaptchaError) -> JSONResponse:
        return _make_response(403, str(exc), "NEED_CAPTCHA")

    @app.exception_handler(MFARequiredError)
    async def _mfa_required(request: Request, exc: MFARequiredError) -> JSONResponse:
        return _make_response(403, str(exc), "MFA_REQUIRED")

    @app.exception_handler(MFAFailedError)
    async def _mfa_failed(request: Request, exc: MFAFailedError) -> JSONResponse:
        return _make_response(403, str(exc), "MFA_FAILED")

    @app.exception_handler(IPBlockedError)
    async def _ip_blocked(request: Request, exc: IPBlockedError) -> JSONResponse:
        return _make_response(429, str(exc), "IP_BLOCKED")

    @app.exception_handler(CASProtocolError)
    async def _cas_protocol(request: Request, exc: CASProtocolError) -> JSONResponse:
        return _make_response(502, str(exc), "CAS_PROTOCOL_ERROR")

    @app.exception_handler(NotLoggedInError)
    async def _not_logged_in(request: Request, exc: NotLoggedInError) -> JSONResponse:
        return _make_response(401, str(exc))

    @app.exception_handler(JWXTProtocolError)
    async def _jwxt_protocol(request: Request, exc: JWXTProtocolError) -> JSONResponse:
        return _make_response(502, str(exc), "JWXT_PROTOCOL_ERROR")

    @app.exception_handler(JWXTBusinessError)
    async def _jwxt_business(request: Request, exc: JWXTBusinessError) -> JSONResponse:
        return _make_response(422, str(exc), str(exc.code))

    @app.exception_handler(CASError)
    async def _cas_error(request: Request, exc: CASError) -> JSONResponse:
        return _make_response(500, str(exc), "CAS_ERROR")
