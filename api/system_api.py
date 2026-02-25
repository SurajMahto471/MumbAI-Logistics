from __future__ import annotations

from fastapi import APIRouter


router = APIRouter(prefix="/system", tags=["system"])

_AUTONOMY_HALTED: bool = False


def is_autonomy_halted() -> bool:
    return _AUTONOMY_HALTED


@router.post("/halt")
async def halt() -> dict[str, bool]:
    """
    Kill switch to stop all autonomous bookings.
    """
    global _AUTONOMY_HALTED
    _AUTONOMY_HALTED = True
    return {"autonomy_halted": _AUTONOMY_HALTED}


@router.post("/resume")
async def resume() -> dict[str, bool]:
    """
    Resume autonomous bookings after a halt.
    """
    global _AUTONOMY_HALTED
    _AUTONOMY_HALTED = False
    return {"autonomy_halted": _AUTONOMY_HALTED}


@router.get("/status")
async def status() -> dict[str, bool]:
    return {"autonomy_halted": _AUTONOMY_HALTED}


__all__ = ["router", "is_autonomy_halted"]

