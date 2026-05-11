"""路由聚合。"""

from ysu_api.routers.auth import router as auth_router
from ysu_api.routers.jwxt import router as jwxt_router

__all__ = ["auth_router", "jwxt_router"]
