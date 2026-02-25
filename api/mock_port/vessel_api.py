from __future__ import annotations

from datetime import datetime, timedelta
from enum import Enum
from typing import List, Literal

import random

from fastapi import APIRouter
from pydantic import BaseModel, Field


router = APIRouter(prefix="/mock-port", tags=["mock-port"])


class VesselStatus(str, Enum):
    MOORED = "Moored"
    WAITING = "Waiting"
    DELAYED = "Delayed"


class ContainerInfo(BaseModel):
    container_id: str
    vessel_status: VesselStatus
    discharge_time: datetime
    current_congestion_level: float = Field(ge=0.0, le=1.0)


class ChaosEvent(BaseModel):
    event_type: Literal["PORT_STRIKE", "MONSOON_SURGE"]
    description: str


_CONTAINERS_DB: List[ContainerInfo] = []
_LAST_CHAOS_EVENT: ChaosEvent | None = None


def _seed_mock_containers() -> None:
    global _CONTAINERS_DB
    if _CONTAINERS_DB:
        return

    now = datetime.utcnow()
    _CONTAINERS_DB = [
        ContainerInfo(
            container_id="JNPT-C-1001",
            vessel_status=VesselStatus.MOORED,
            discharge_time=now + timedelta(hours=2),
            current_congestion_level=0.3,
        ),
        ContainerInfo(
            container_id="JNPT-C-2002",
            vessel_status=VesselStatus.WAITING,
            discharge_time=now + timedelta(hours=5),
            current_congestion_level=0.6,
        ),
        ContainerInfo(
            container_id="JNPT-C-3003",
            vessel_status=VesselStatus.DELAYED,
            discharge_time=now + timedelta(hours=8),
            current_congestion_level=0.8,
        ),
    ]


@router.get("/containers", response_model=List[ContainerInfo])
async def list_containers() -> List[ContainerInfo]:
    """
    Return a synthetic list of containers currently associated with JNPT.

    In a real deployment this would proxy PCS 1x / terminal APIs.
    """
    _seed_mock_containers()
    return _CONTAINERS_DB


@router.post("/chaos", response_model=ChaosEvent)
async def trigger_chaos_event() -> ChaosEvent:
    """
    Chaos Monkey endpoint to simulate disruptive port events.

    Randomly emits either a 'Port Strike' or 'Monsoon Surge' and mutates
    internal congestion levels to stress-test the predictive engine.
    """
    global _LAST_CHAOS_EVENT, _CONTAINERS_DB

    _seed_mock_containers()

    event_type: Literal["PORT_STRIKE", "MONSOON_SURGE"] = random.choice(
        ["PORT_STRIKE", "MONSOON_SURGE"]
    )

    if event_type == "PORT_STRIKE":
        description = "Simulated labour strike leading to severe berthing delays."
        # Spike congestion to near-gridlock.
        for c in _CONTAINERS_DB:
            c.current_congestion_level = min(1.0, c.current_congestion_level + 0.4)
            if c.vessel_status is not VesselStatus.MOORED:
                c.vessel_status = VesselStatus.DELAYED
    else:
        description = "Monsoon surge causing weather-related slowdowns at JNPT."
        # Moderately increase congestion to reflect weather impact.
        for c in _CONTAINERS_DB:
            c.current_congestion_level = min(1.0, c.current_congestion_level + 0.2)
            if c.vessel_status is VesselStatus.WAITING:
                c.vessel_status = VesselStatus.DELAYED

    _LAST_CHAOS_EVENT = ChaosEvent(event_type=event_type, description=description)
    return _LAST_CHAOS_EVENT


@router.get("/chaos/last", response_model=ChaosEvent | None)
async def get_last_chaos_event() -> ChaosEvent | None:
    """Expose the last triggered chaos event for observability."""
    return _LAST_CHAOS_EVENT


__all__ = [
    "router",
    "VesselStatus",
    "ContainerInfo",
    "ChaosEvent",
]

