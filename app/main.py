from typing import Annotated
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from starlette.status import HTTP_200_OK, HTTP_429_TOO_MANY_REQUESTS
import logging
import os
import sys

from app.config import Settings
from app.logging_config import configure_logging
from app.rate_limit import SlidingWindowRateLimiter
from app.schemas import AuthRequest, AuthResponse
from app.services.ldap_service import LdapService


def get_version() -> str:
    try:
        return open("VERSION", "r", encoding="utf-8").read().strip()
    except FileNotFoundError:
        return "0.0.0"


def _guess_bind() -> tuple[str, int]:
    host = "127.0.0.1"
    port = 8000
    argv = sys.argv[1:]
    for i, arg in enumerate(argv):
        if arg == "--host" and i + 1 < len(argv):
            host = argv[i + 1]
        if arg.startswith("--host="):
            host = arg.split("=", 1)[1]
        if arg == "--port" and i + 1 < len(argv):
            try:
                port = int(argv[i + 1])
            except ValueError:
                pass
        if arg.startswith("--port="):
            try:
                port = int(arg.split("=", 1)[1])
            except ValueError:
                pass
    return host, port


settings = Settings()
configure_logging()
logger = logging.getLogger("startup")
app = FastAPI(title=settings.app_name)
templates = Jinja2Templates(directory="app/templates")
rate_limiter = SlidingWindowRateLimiter()


# Dependency factory to enable test overrides
_DEF_SERVICE = LdapService(settings)

def get_ldap_service() -> LdapService:
    return _DEF_SERVICE


@app.on_event("startup")
async def _print_startup_info() -> None:
    version = get_version()
    logger.info(
        "App started | version=%s | app_name=%s",
        version,
        settings.app_name,
    )
    logger.info(
        "LDAP config | uri=%s | use_ssl=%s | timeout=%ss | user_base_dn=%s | search_attr=%s | domain=%s | service_bind=%s",
        settings.ldap_server_uri,
        settings.ldap_use_ssl,
        settings.ldap_timeout_seconds,
        settings.ldap_user_base_dn,
        settings.ldap_search_attribute,
        settings.ldap_domain,
        "yes" if settings.ldap_bind_dn and settings.ldap_bind_password else "no",
    )
    logger.info(
        "Rate limit | ip=%d/%ds | user_ip=%d/%ds",
        settings.rate_limit_ip_count,
        settings.rate_limit_ip_window_seconds,
        settings.rate_limit_user_ip_count,
        settings.rate_limit_user_ip_window_seconds,
    )
    logger.info(
        "Runtime | python=%s | venv=%s | cwd=%s",
        sys.executable,
        os.environ.get("VIRTUAL_ENV") or sys.prefix,
        os.getcwd(),
    )
    # Listening address (best-effort from argv)
    host, port = _guess_bind()
    logger.info("Listening on http://%s:%d", host, port)
    # Endpoint summary
    try:
        routes_summary = []
        for r in app.routes:
            methods = getattr(r, "methods", None)
            path = getattr(r, "path", None)
            if not methods or not path:
                continue
            for m in sorted(methods):
                if m in {"HEAD", "OPTIONS"}:
                    continue
                routes_summary.append(f"{m} {path}")
        if routes_summary:
            logger.info("Endpoints: %s", ", ".join(routes_summary))
    except Exception:
        pass


@app.get("/")
async def root(request: Request):
    version = get_version()
    return templates.TemplateResponse(
        "index.html", {"request": request, "version": version, "app_name": settings.app_name}
    )


@app.get("/healthz")
async def healthz() -> dict:
    return {"status": "ok", "version": get_version()}


@app.post("/auth/check", response_model=AuthResponse)
async def auth_check(request: Request, payload: AuthRequest, svc: Annotated[LdapService, Depends(get_ldap_service)]):
    client_ip = request.client.host if request.client else "unknown"

    # IP-only rate limit
    ip_key = f"ip:{client_ip}"
    if not rate_limiter.allow(ip_key, settings.rate_limit_ip_count, settings.rate_limit_ip_window_seconds):
        raise HTTPException(status_code=HTTP_429_TOO_MANY_REQUESTS, detail="rate_limit_ip_exceeded")

    # User+IP rate limit
    user_key = f"user_ip:{client_ip}:{payload.username.lower()}"
    if not rate_limiter.allow(
        user_key,
        settings.rate_limit_user_ip_count,
        settings.rate_limit_user_ip_window_seconds,
    ):
        raise HTTPException(status_code=HTTP_429_TOO_MANY_REQUESTS, detail="rate_limit_user_ip_exceeded")

    ok, _reason, info = svc.authenticate(payload.username, payload.password)
    return AuthResponse(authenticated=bool(ok), info=info)
