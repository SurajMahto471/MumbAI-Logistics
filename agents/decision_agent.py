from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List

import httpx
from pydantic import BaseModel

from core.routing.engine import RoutePlan, RoutePreference, find_optimal_path
from agents.carbon_agent import calculate_carbon_impact
from api.websocket_manager import manager as websocket_manager
from api.system_api import is_autonomy_halted


class DecisionStatus(str, Enum):
    AUTO_BOOKED = "AUTO_BOOKED"
    PENDING_APPROVAL = "PENDING_APPROVAL"


class DecisionLog(BaseModel):
    decision_id: str
    created_at: datetime
    origin: str
    destination: str
    delay_probability: float
    chosen_strategy: str
    status: DecisionStatus
    estimated_cost_inr: float
    tracking_id: str | None = None
    reasoning: str
    carbon_saved_kg: float
    rationale: str
    options_summary: List[Dict[str, Any]]


@dataclass(frozen=True)
class DelayAlert:
    origin: str
    destination: str
    delay_probability: float
    alert_time: datetime
    primary_congestion: float


class DecisionAgent:
    """
    Agent that turns delay alerts into concrete routing and booking actions.
    """

    def __init__(
        self,
        *,
        trucking_base_url: str,
        auto_approval_threshold_inr: float = 50_000.0,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._trucking_base_url = trucking_base_url.rstrip("/")
        self._auto_approval_threshold_inr = auto_approval_threshold_inr
        self._client = http_client or httpx.AsyncClient()

    async def handle_delay_alert(
        self,
        alert: DelayAlert,
    ) -> DecisionLog:
        """
        Compute [Fastest, Cheapest, Greenest] options and decide booking behaviour.
        """
        fastest = find_optimal_path(
            origin=alert.origin,
            destination=alert.destination,
            current_time=alert.alert_time,
            preference=RoutePreference.FASTEST,
            primary_congestion=alert.primary_congestion,
        )
        cheapest = find_optimal_path(
            origin=alert.origin,
            destination=alert.destination,
            current_time=alert.alert_time,
            preference=RoutePreference.CHEAPEST,
            primary_congestion=alert.primary_congestion,
        )
        greenest = find_optimal_path(
            origin=alert.origin,
            destination=alert.destination,
            current_time=alert.alert_time,
            preference=RoutePreference.GREENEST,
            primary_congestion=alert.primary_congestion,
        )

        options = {
            "FASTEST": fastest,
            "CHEAPEST": cheapest,
            "GREENEST": greenest,
        }

        # Naive cost model: base per-km from trucking mock, plus route tolls.
        vehicles_resp = await self._client.get(f"{self._trucking_base_url}/trucking/get_vehicles")
        vehicles_resp.raise_for_status()
        pricing = vehicles_resp.json()
        effective_cost_per_km: float = float(pricing["effective_cost_per_km"])

        def estimate_cost(route: RoutePlan) -> float:
            return route.total_distance_km * effective_cost_per_km + route.total_toll_inr

        costs = {key: estimate_cost(plan) for key, plan in options.items()}

        # Strategy: prioritise FASTEST when delay is severe, else CHEAPEST.
        if alert.delay_probability > 0.8:
            chosen_key = "FASTEST"
        elif alert.delay_probability > 0.6:
            chosen_key = "CHEAPEST"
        else:
            chosen_key = "GREENEST"

        chosen_plan = options[chosen_key]
        chosen_cost = costs[chosen_key]

        # Use FASTEST as baseline "original" route for carbon comparison.
        baseline_plan = fastest
        carbon = calculate_carbon_impact(baseline=baseline_plan, chosen=chosen_plan)

        tracking_id: str | None = None
        status: DecisionStatus
        reasoning: str
        rationale: str

        if not is_autonomy_halted() and chosen_cost <= self._auto_approval_threshold_inr:
            # Auto-book with trucking fleet mock.
            distance_km = chosen_plan.total_distance_km
            book_payload = {
                "origin": chosen_plan.origin,
                "destination": chosen_plan.destination,
                "distance_km": distance_km,
                "vehicle_type": "32FT_MXL",
            }
            resp = await self._client.post(
                f"{self._trucking_base_url}/trucking/book_shipment",
                json=book_payload,
            )
            resp.raise_for_status()
            booking = resp.json()
            tracking_id = str(booking["tracking_id"])
            status = DecisionStatus.AUTO_BOOKED
            reasoning = (
                f"Auto-booked shipment using {chosen_key} strategy; "
                f"estimated cost INR {chosen_cost:.2f} within auto-approval threshold."
            )
            rationale = (
                f"Chose {chosen_key} route to mitigate port delays while staying under "
                f"the cost ceiling and improving carbon impact by {carbon.carbon_saved_kg:.1f} kg CO2."
            )
        else:
            status = DecisionStatus.PENDING_APPROVAL
            reasoning = (
                f"Estimated cost INR {chosen_cost:.2f} exceeds threshold "
                f"INR {self._auto_approval_threshold_inr:.2f}; awaiting manual approval."
            )
            if is_autonomy_halted():
                rationale = (
                    f"Autonomous bookings are halted; {chosen_key} route requires manual approval "
                    f"despite estimated cost INR {chosen_cost:.2f}."
                )
            else:
                rationale = (
                    f"Deferred booking for {chosen_key} route due to high cost despite potential "
                    f"delay reduction; manual review required."
                )

        options_summary: List[Dict[str, Any]] = []
        for key, plan in options.items():
            options_summary.append(
                {
                    "strategy": key,
                    "total_distance_km": plan.total_distance_km,
                    "estimated_travel_time_hours": plan.estimated_travel_time_hours,
                    "total_toll_inr": plan.total_toll_inr,
                    "estimated_cost_inr": costs[key],
                    "description": plan.description,
                }
            )

        decision_id = f"DEC-{int(alert.alert_time.timestamp())}"

        log = DecisionLog(
            decision_id=decision_id,
            created_at=datetime.utcnow(),
            origin=alert.origin,
            destination=alert.destination,
            delay_probability=alert.delay_probability,
            chosen_strategy=chosen_key,
            status=status,
            estimated_cost_inr=chosen_cost,
            tracking_id=tracking_id,
            reasoning=reasoning,
            carbon_saved_kg=carbon.carbon_saved_kg,
            rationale=rationale,
            options_summary=options_summary,
        )

        # Fire-and-forget broadcast of this decision to any dashboards.
        try:
            await websocket_manager.broadcast_decision(log.model_dump())
        except Exception:
            # WebSocket broadcasting should never break core decision flow.
            pass

        return log


__all__ = [
    "DecisionAgent",
    "DecisionLog",
    "DecisionStatus",
    "DelayAlert",
]

