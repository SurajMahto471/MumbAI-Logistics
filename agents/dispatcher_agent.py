from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict

from core.routing.mumbai_rto_logic import (
    MumbaiZone,
    is_heavy_vehicle_allowed,
    next_allowed_entry_time,
)
from agents.predictor_agent import PredictorAgent, ContainerSnapshot


@dataclass(frozen=True)
class RouteRequest:
    origin: str
    destination: str
    planned_departure_time: datetime


@dataclass(frozen=True)
class RouteOption:
    origin: str
    destination: str
    departure_time: datetime
    estimated_arrival_time: datetime
    description: str


class DispatcherAgent:
    """
    Dispatcher responsible for deciding whether to reroute and selecting
    an RTO-compliant alternative route.
    """

    def __init__(
        self,
        predictor: PredictorAgent,
        rto_zone: MumbaiZone = MumbaiZone.GREATER_MUMBAI,
    ) -> None:
        self._predictor = predictor
        self._rto_zone = rto_zone

    async def evaluate_and_dispatch(
        self,
        *,
        route: RouteRequest,
        now: datetime,
    ) -> Dict[str, Any]:
        """
        Evaluate delay probability and, if high, compute an alternative route.

        Returns a structured payload that can be exposed directly via API.
        """
        containers = await self._predictor.fetch_containers()
        delay_probability = self._predictor.calculate_delay_probability(
            containers=containers,
            now=now,
        )

        decision: Dict[str, Any] = {
            "delay_probability": delay_probability,
            "reroute_triggered": False,
            "alternative_route": None,
        }

        if delay_probability <= 0.7:
            return decision

        alternative = self.get_alternative_route(route=route, now=now)
        decision["reroute_triggered"] = True
        decision["alternative_route"] = {
            "origin": alternative.origin,
            "destination": alternative.destination,
            "departure_time": alternative.departure_time.isoformat(),
            "estimated_arrival_time": alternative.estimated_arrival_time.isoformat(),
            "description": alternative.description,
        }
        return decision

    def get_alternative_route(self, *, route: RouteRequest, now: datetime) -> RouteOption:
        """
        Compute an alternative route that respects Mumbai RTO no-entry restrictions.

        For now we model this as:
        - If the planned departure violates RTO, shift departure to the next allowed time.
        - Assume a simple fixed travel time of 3 hours for ETA calculations.
        """
        departure = route.planned_departure_time
        if not is_heavy_vehicle_allowed(departure, self._rto_zone):
            # Schedule just after the next allowed window start, e.g. 21:01.
            departure = next_allowed_entry_time(departure, self._rto_zone) + timedelta(
                minutes=1
            )

        eta = departure + timedelta(hours=3)

        return RouteOption(
            origin=route.origin,
            destination=route.destination,
            departure_time=departure,
            estimated_arrival_time=eta,
            description=(
                "Rerouted to comply with Mumbai RTO no-entry windows. "
                "Travel time is approximated; integrate OSRM for real ETAs."
            ),
        )


__all__ = [
    "RouteRequest",
    "RouteOption",
    "DispatcherAgent",
]

