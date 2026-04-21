"""FastAPI entrypoint for Synapse-Table backend."""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.api import health, negotiate
from app.core.config import get_settings
from app.core.orjson_response import ORJSONResponse


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    app = FastAPI(
        title="Synapse-Table",
        description="Multi-Agent Bio-Digital Twin & Nutrition Negotiator",
        version="0.1.0",
        default_response_class=ORJSONResponse,
    )

    # --- Rate limiter (installed BEFORE routers so decorators pick it up) ---
    limiter = Limiter(
        key_func=get_remote_address,
        default_limits=[settings.per_ip_rate_limit],
    )
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # --- CORS (allowlist only; no wildcard) --------------------------------
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Authorization"],
    )

    # --- Body size cap -----------------------------------------------------
    @app.middleware("http")
    async def limit_body_size(request: Request, call_next):
        cl = request.headers.get("content-length")
        if cl is not None:
            try:
                if int(cl) > settings.request_body_max_bytes:
                    return JSONResponse(
                        status_code=413, content={"detail": "request body too large"}
                    )
            except ValueError:
                pass
        return await call_next(request)

    # --- Security headers --------------------------------------------------
    @app.middleware("http")
    async def security_headers(request: Request, call_next) -> Response:
        resp: Response = await call_next(request)
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        return resp

    # --- Routers -----------------------------------------------------------
    app.include_router(health.router)
    app.include_router(negotiate.router)

    return app


app = create_app()
