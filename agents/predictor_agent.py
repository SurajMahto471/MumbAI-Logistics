from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, time
from typing import List

import httpx

from core.routing.mumbai_rto_logic import (
    MumbaiZone,
    get_no_entry_windows,
    is_heavy_vehicle_allowed,
)


@dataclass(frozen=True)
class ContainerSnapshot:
    container_id: str
    vessel_status: str
    discharge_time: datetime
    current_congestion_level: float


class PredictorAgent:
    """
    Lightweight predictive engine that fuses:
    - Mock JNPT port state
    - Mumbai RTO no-entry windows
    - A Monsoon multiplier

    Designed to be orchestrated inside a LangGraph / CrewAI-style workflow.
    """

    def __init__(
        self,
        *,
        base_url: str,
        rto_zone: MumbaiZone = MumbaiZone.GREATER_MUMBAI,
        is_monsoon: bool = False,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._rto_zone = rto_zone
        self._is_monsoon = is_monsoon
        self._client = http_client or httpx.AsyncClient()

    async def fetch_containers(self) -> List[ContainerSnapshot]:
        """
        Pull current JNPT containers from the mock port API.

        The agent remains decoupled from FastAPI models by working on
        its own pure-Python dataclass representation.
        """
        url = f"{self._base_url}/mock-port/containers"
        response = await self._client.get(url, timeout=5.0)
        response.raise_for_status()
        payload = response.json()

        snapshots: List[ContainerSnapshot] = []
        for item in payload:
            snapshots.append(
                ContainerSnapshot(
                    container_id=str(item["container_id"]),
                    vessel_status=str(item["vessel_status"]),
                    discharge_time=datetime.fromisoformat(item["discharge_time"]),
                    current_congestion_level=float(item["current_congestion_level"]),
                )
            )
        return snapshots

    def calculate_delay_probability(
        self,
        *,
        containers: List[ContainerSnapshot],
        now: datetime,
    ) -> float:
        """
        Heuristic delay probability combining congestion, RTO proximity, and monsoon.

        - Base score: max congestion across containers.
        - RTO factor: increases score if we are in or close to a no-entry window.
        - Monsoon multiplier: simple scalar multiplier when `is_monsoon` is true.
        """
        if not containers:
            return 0.0

        base_congestion_score = max(c.current_congestion_level for c in containers)

        rto_factor = self._compute_rto_factor(now)
        monsoon_multiplier = 1.5 if self._is_monsoon else 1.0

        raw_score = (base_congestion_score + rto_factor) * monsoon_multiplier
        # Clamp to [0, 1].
        return max(0.0, min(1.0, raw_score))

    def _compute_rto_factor(self, now: datetime) -> float:
        """
        Derive an additive risk factor based on RTO no-entry timing.

        - If currently in a no-entry window: strong penalty (0.5).
        - If within 60 minutes of the next no-entry start: moderate penalty (0.3).
        - Otherwise: no penalty.
        """
        if is_heavy_vehicle_allowed(now, self._rto_zone) is False:
            return 0.5

        minutes_to_next_block = self._minutes_until_next_no_entry_start(now)
        if minutes_to_next_block is not None and minutes_to_next_block <= 60:
            return 0.3
        return 0.0

    def _minutes_until_next_no_entry_start(self, now: datetime) -> int | None:
        """Return minutes until the next no-entry window begins, if any."""
        current_time: time = now.timetz().replace(tzinfo=None) if now.tzinfo else now.time()

        windows = get_no_entry_windows(self._rto_zone)
        if not windows:
            return None

        candidates: List[int] = []
        for window in windows:
            start = window.start
            # Compute delta in minutes within a 24h horizon.
            today_start = datetime.combine(now.date(), start)
            if today_start < now:
                today_start = today_start + timedelta(days=1)
            delta_minutes = int((today_start - now).total_seconds() // 60)
            if delta_minutes >= 0:
                candidates.append(delta_minutes)

        if not candidates:
            return None
        return min(candidates)


__all__ = [
    "ContainerSnapshot",
    "PredictorAgent",
]

