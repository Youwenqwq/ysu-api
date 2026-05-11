"""FastAPI 应用入口。"""

from __future__ import annotations

import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ysu_api import __version__
from ysu_api.exc_handlers import register_exception_handlers
from ysu_api.routers import auth_router, jwxt_router

logging.basicConfig(
    level=os.getenv("YSU_API_LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _build_app() -> FastAPI:
    app = FastAPI(
        title="YSU API",
        description="燕山大学统一身份认证与教务系统第三方 API",
        version=__version__,
    )

    register_exception_handlers(app)

    # CORS 配置走环境变量：
    # - ``YSU_API_CORS_ORIGINS``：逗号分隔的来源白名单；为空时关闭跨域。
    #   出于安全考虑禁止 ``*`` 与凭据共用 —— 显式设为 ``*`` 时会自动关闭
    #   ``allow_credentials``，避免触发浏览器策略冲突。
    origins = _split_csv(os.getenv("YSU_API_CORS_ORIGINS", ""))
    if origins:
        allow_credentials = "*" not in origins
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=allow_credentials,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    app.include_router(auth_router, prefix="/auth")
    app.include_router(jwxt_router)

    @app.get("/health", tags=["meta"])
    def health_check() -> dict[str, str]:
        """健康检查。"""
        return {"status": "ok"}

    return app


app = _build_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "ysu_api.main:app",
        host=os.getenv("YSU_API_HOST", "0.0.0.0"),
        port=int(os.getenv("YSU_API_PORT", "11920")),
        reload=os.getenv("YSU_API_RELOAD", "0") == "1",
    )
