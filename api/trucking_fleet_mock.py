from __future__ import annotations

from datetime import datetime
from typing import List

import random
import uuid

from fastapi import APIRouter
from pydantic import BaseModel, Field


router = APIRouter(prefix="/trucking", tags=["trucking"])


class Vehicle(BaseModel):
    vehicle_id: str
    vehicle_type: str
    gps_lat: float
    gps_lng: float
    available: bool = True


class VehiclesResponse(BaseModel):
    vehicles: List[Vehicle]
    base_cost_per_km: float
    demand_surcharge: float
    effective_cost_per_km: float


class BookShipmentRequest(BaseModel):
    origin: str
    destination: str
    distance_km: float = Field(ge=0.0)
    vehicle_type: str


class BookShipmentResponse(BaseModel):
    tracking_id: str
    booked_at: datetime
    vehicle_type: str
    origin: str
    destination: str
    distance_km: float
    estimated_cost_inr: float


_BASE_COST_PER_KM: float = 75.0  # INR
_DEMAND_SURCHARGE: float = 1.0

_VEHICLES_DB: List[Vehicle] = [
    Vehicle(
        vehicle_id="MH04-AA-1234",
        vehicle_type="32FT_MXL",
        gps_lat=19.033,
        gps_lng=72.855,
    ),
    Vehicle(
        vehicle_id="MH46-BB-5678",
        vehicle_type="20FT_TRAILER",
        gps_lat=18.95,
        gps_lng=72.95,
    ),
    Vehicle(
        vehicle_id="MH06-CC-9101",
        vehicle_type="40FT_TRAILER",
        gps_lat=18.95,
        gps_lng=72.85,
    ),
]


def _update_demand_surcharge() -> None:
    """
    Toy dynamic pricing model for demand surcharge.

    For now we simply sample a multiplier in [0.8, 1.5] to emulate
    low/high demand periods.
    """
    global _DEMAND_SURCHARGE
    _DEMAND_SURCHARGE = round(random.uniform(0.8, 1.5), 2)


@router.get("/get_vehicles", response_model=VehiclesResponse)
async def get_vehicles() -> VehiclesResponse:
    """
    Return a snapshot of available vehicles and current per-km pricing.
    """
    _update_demand_surcharge()
    effective_cost_per_km = round(_BASE_COST_PER_KM * _DEMAND_SURCHARGE, 2)

    return VehiclesResponse(
        vehicles=_VEHICLES_DB,
        base_cost_per_km=_BASE_COST_PER_KM,
        demand_surcharge=_DEMAND_SURCHARGE,
        effective_cost_per_km=effective_cost_per_km,
    )


@router.post("/book_shipment", response_model=BookShipmentResponse)
async def book_shipment(payload: BookShipmentRequest) -> BookShipmentResponse:
    """
    Simulate shipment booking and return a synthetic tracking identifier.
    """
    _update_demand_surcharge()
    effective_cost_per_km = _BASE_COST_PER_KM * _DEMAND_SURCHARGE
    estimated_cost = round(payload.distance_km * effective_cost_per_km, 2)

    tracking_id = f"TRK-{uuid.uuid4().hex[:10].upper()}"

    return BookShipmentResponse(
        tracking_id=tracking_id,
        booked_at=datetime.utcnow(),
        vehicle_type=payload.vehicle_type,
        origin=payload.origin,
        destination=payload.destination,
        distance_km=payload.distance_km,
        estimated_cost_inr=estimated_cost,
    )


__all__ = [
    "router",
    "Vehicle",
    "VehiclesResponse",
    "BookShipmentRequest",
    "BookShipmentResponse",
]

