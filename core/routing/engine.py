from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum, auto
from typing import List

from core.routing.mumbai_rto_logic import MumbaiZone, is_heavy_vehicle_allowed


class RoutePreference(Enum):
    FASTEST = auto()
    CHEAPEST = auto()
    GREENEST = auto()


@dataclass(frozen=True)
class RouteSegment:
    name: str
    distance_km: float
    base_speed_kmph: float
    toll_inr: float
    zone: MumbaiZone


@dataclass(frozen=True)
class RoutePlan:
    origin: str
    destination: str
    segments: List[RouteSegment]
    total_distance_km: float
    estimated_travel_time_hours: float
    total_toll_inr: float
    description: str


def _sion_panvel_route() -> List[RouteSegment]:
    return [
        RouteSegment(
            name="Sion-Panvel Highway",
            distance_km=35.0,
            base_speed_kmph=35.0,
            toll_inr=200.0,
            zone=MumbaiZone.GREATER_MUMBAI,
        )
    ]


def _atal_setu_route() -> List[RouteSegment]:
    """
    Atal Setu (MTHL): high-speed, toll-heavy alternative.
    """
    return [
        RouteSegment(
            name="Atal Setu (MTHL)",
            distance_km=22.0,
            base_speed_kmph=80.0,
            toll_inr=1200.0,
            zone=MumbaiZone.OTHER,  # largely outside strict South Mumbai bans
        )
    ]


def _secondary_arterial_route() -> List[RouteSegment]:
    return [
        RouteSegment(
            name="Eastern Freeway + Local Arterials",
            distance_km=40.0,
            base_speed_kmph=30.0,
            toll_inr=100.0,
            zone=MumbaiZone.SOUTH_MUMBAI,
        )
    ]


def _apply_congestion_penalty(
    segments: List[RouteSegment],
    primary_congestion: float,
    is_primary: bool,
) -> float:
    """
    Simple travel time estimate including congestion.

    - For primary route (Sion-Panvel), congestion multiplies travel time strongly.
    - For alternatives, congestion has weaker effect.
    """
    total_hours = 0.0
    for seg in segments:
        base_hours = seg.distance_km / max(seg.base_speed_kmph, 1.0)
        if is_primary:
            congestion_multiplier = 1.0 + 1.5 * primary_congestion
        else:
            congestion_multiplier = 1.0 + 0.5 * primary_congestion
        total_hours += base_hours * congestion_multiplier
    return total_hours


def _route_is_rto_compliant(segments: List[RouteSegment], current_time: datetime) -> bool:
    """
    Check if any segment falls entirely within a no-entry zone at current_time.
    """
    for seg in segments:
        if not is_heavy_vehicle_allowed(current_time, seg.zone):
            return False
    return True


def find_optimal_path(
    origin: str,
    destination: str,
    current_time: datetime,
    preference: RoutePreference = RoutePreference.FASTEST,
    primary_congestion: float = 0.5,
) -> RoutePlan:
    """
    Core routing heuristic for MumbAI-Logistics.

    - Primary route: Sion-Panvel Highway (subject to RTO and congestion).
    - Alternative 1: Atal Setu (MTHL) — high-speed, toll-heavy.
    - Alternative 2: Secondary arterials through South Mumbai.

    `primary_congestion` generally comes from the predictive engine.
    """
    primary_segments = _sion_panvel_route()
    atal_setu_segments = _atal_setu_route()
    secondary_segments = _secondary_arterial_route()

    candidates: List[RoutePlan] = []

    # Primary route
    if _route_is_rto_compliant(primary_segments, current_time):
        travel_hours = _apply_congestion_penalty(
            primary_segments, primary_congestion, is_primary=True
        )
        total_distance = sum(s.distance_km for s in primary_segments)
        total_toll = sum(s.toll_inr for s in primary_segments)
        candidates.append(
            RoutePlan(
                origin=origin,
                destination=destination,
                segments=primary_segments,
                total_distance_km=total_distance,
                estimated_travel_time_hours=travel_hours,
                total_toll_inr=total_toll,
                description="Primary corridor via Sion-Panvel Highway.",
            )
        )

    # Atal Setu (MTHL) high-speed alternative
    if _route_is_rto_compliant(atal_setu_segments, current_time):
        travel_hours = _apply_congestion_penalty(
            atal_setu_segments, primary_congestion * 0.5, is_primary=False
        )
        total_distance = sum(s.distance_km for s in atal_setu_segments)
        total_toll = sum(s.toll_inr for s in atal_setu_segments)
        candidates.append(
            RoutePlan(
                origin=origin,
                destination=destination,
                segments=atal_setu_segments,
                total_distance_km=total_distance,
                estimated_travel_time_hours=travel_hours,
                total_toll_inr=total_toll,
                description=(
                    "High-speed alternative via Atal Setu (MTHL); "
                    "toll-heavy but resilient to traditional corridor congestion."
                ),
            )
        )

    # Secondary arterials
    if _route_is_rto_compliant(secondary_segments, current_time):
        travel_hours = _apply_congestion_penalty(
            secondary_segments, primary_congestion, is_primary=False
        )
        total_distance = sum(s.distance_km for s in secondary_segments)
        total_toll = sum(s.toll_inr for s in secondary_segments)
        candidates.append(
            RoutePlan(
                origin=origin,
                destination=destination,
                segments=secondary_segments,
                total_distance_km=total_distance,
                estimated_travel_time_hours=travel_hours,
                total_toll_inr=total_toll,
                description="Fallback via Eastern Freeway and local arterials.",
            )
        )

    if not candidates:
        # If everything is blocked, default to primary definition without RTO consideration
        primary_distance = sum(s.distance_km for s in primary_segments)
        primary_toll = sum(s.toll_inr for s in primary_segments)
        travel_hours = _apply_congestion_penalty(
            primary_segments, primary_congestion, is_primary=True
        )
        return RoutePlan(
            origin=origin,
            destination=destination,
            segments=primary_segments,
            total_distance_km=primary_distance,
            estimated_travel_time_hours=travel_hours,
            total_toll_inr=primary_toll,
            description="Fallback via Sion-Panvel (RTO-blocked but no viable alternative).",
        )

    # Selection logic based on preference.
    if preference is RoutePreference.FASTEST:
        chosen = min(candidates, key=lambda r: r.estimated_travel_time_hours)
    elif preference is RoutePreference.CHEAPEST:
        chosen = min(candidates, key=lambda r: r.total_toll_inr)
    else:  # GREENEST: approximate by minimal distance and congestion
        chosen = min(
            candidates,
            key=lambda r: (r.total_distance_km, r.estimated_travel_time_hours),
        )

    return chosen


__all__ = [
    "RoutePreference",
    "RouteSegment",
    "RoutePlan",
    "find_optimal_path",
]

