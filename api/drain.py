"""Local-only control to stop taking new speech before a restart (see deploy/safe-restart.sh)."""
from __future__ import annotations

import ipaddress

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from api.access import AccessDenied

router = APIRouter()

# A reverse proxy always adds one of these; a direct local caller does not.
PROXY_HEADERS = ("x-real-ip", "x-forwarded-for", "x-forwarded-host", "forwarded")


class DrainRequest(BaseModel):
    draining: bool


def authorize_control(request: Request) -> None:
    """Allow only the admin key, from a direct loopback connection (never through the proxy)."""
    peer = request.client.host if request.client else ""
    try:
        direct = ipaddress.ip_address(peer).is_loopback
    except ValueError:
        direct = False
    if not direct or any(name in request.headers for name in PROXY_HEADERS):
        raise HTTPException(403, "Local access only")
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    try:
        if scheme.lower() != "bearer" or not token:
            raise AccessDenied("Admin key required", 401)
        request.app.state.access.check_admin(token.strip(), peer)
    except AccessDenied as exc:
        raise HTTPException(exc.status_code, exc.message) from None


def drain_state(request: Request) -> dict:
    limiter = request.app.state.limiter
    return {"draining": limiter.draining, "active": limiter.active_total,
            "queued": len(limiter.pending), "idle": limiter.idle}


@router.get("/internal/drain", include_in_schema=False)
async def get_drain(request: Request):
    authorize_control(request)
    return drain_state(request)


@router.post("/internal/drain", include_in_schema=False)
async def set_drain(request: Request, data: DrainRequest):
    authorize_control(request)
    await request.app.state.limiter.set_draining(data.draining)
    return drain_state(request)
