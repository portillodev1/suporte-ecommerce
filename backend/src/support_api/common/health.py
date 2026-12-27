"""Rotas de saúde."""

from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from support_api.context import AppContext, get_context

router = APIRouter(prefix="/health")


@router.get("/live")
async def live() -> dict[str, str]:
    return {"status": "live"}


@router.get("/ready")
async def ready(context: Annotated[AppContext, Depends(get_context)]) -> JSONResponse:
    snapshot = context.readiness.current
    return JSONResponse(asdict(snapshot), 200 if snapshot.status == "ready" else 503)
