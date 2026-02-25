from __future__ import annotations

from dataclasses import dataclass
from datetime import time, datetime, timedelta
from enum import Enum, auto
from typing import List, Tuple


class MumbaiZone(Enum):
    """Coarse-grained zoning for Mumbai RTO restrictions."""

    GREATER_MUMBAI = auto()
    SOUTH_MUMBAI = auto()
    OTHER = auto()


@dataclass(frozen=True)
class NoEntryWindow:
    """Represents a daily recurring no-entry time window."""

    start: time
    end: time

    def contains(self, t: time) -> bool:
        """
        Return True if the given time falls within this window.

        Handles windows that cross midnight as well.
        """
        if self.start <= self.end:
            # Simple same-day window, e.g. 07:00–11:00
            return self.start <= t < self.end

        # Cross-midnight window, e.g. 23:00–05:00
        return t >= self.start or t < self.end


def _greater_mumbai_no_entry_windows() -> List[NoEntryWindow]:
    """
    Heavy vehicle no-entry windows for Greater Mumbai.

    Approximate commonly used windows:
    - 07:00–11:00
    - 17:00–21:00
    """
    return [
        NoEntryWindow(start=time(7, 0), end=time(11, 0)),
        NoEntryWindow(start=time(17, 0), end=time(21, 0)),
    ]


def _south_mumbai_no_entry_windows() -> List[NoEntryWindow]:
    """
    Heavy vehicle no-entry windows for South Mumbai.

    South Mumbai is typically more restrictive; for now we model:
    - 07:00–23:00 (all-day restriction with only night-time allowance)

    This can be refined later with more granular corridors / time bands.
    """
    return [
        NoEntryWindow(start=time(7, 0), end=time(23, 0)),
    ]


def get_no_entry_windows(zone: MumbaiZone) -> Tuple[NoEntryWindow, ...]:
    """
    Return configured no-entry windows for a given Mumbai zone.

    For zones without restrictions (e.g. OTHER), this returns an empty tuple.
    """
    if zone is MumbaiZone.GREATER_MUMBAI:
        return tuple(_greater_mumbai_no_entry_windows())
    if zone is MumbaiZone.SOUTH_MUMBAI:
        return tuple(_south_mumbai_no_entry_windows())
    return tuple()


def is_heavy_vehicle_allowed(
    when: datetime,
    zone: MumbaiZone,
) -> bool:
    """
    Determine whether a heavy vehicle is allowed on road at a given datetime.

    - Evaluates the local wall-clock time against the configured no-entry windows
      for the specified zone.
    - Assumes `when` is already in Asia/Kolkata (IST) or naïve IST.
    """
    current_time: time = when.timetz().replace(tzinfo=None) if when.tzinfo else when.time()

    for window in get_no_entry_windows(zone):
        if window.contains(current_time):
            return False
    return True


def next_allowed_entry_time(
    when: datetime,
    zone: MumbaiZone,
    search_horizon_hours: int = 24,
) -> datetime:
    """
    Compute the next datetime when a heavy vehicle is allowed to enter.

    This performs a simple, deterministic search across the next `search_horizon_hours`
    hours in minute increments. It is designed for planning and dispatcher-style use,
    not ultra-low-latency micro-optimization.
    """
    if search_horizon_hours <= 0:
        raise ValueError("search_horizon_hours must be positive")

    # Minute-wise scan up to the horizon.
    step_minutes = 1
    max_minutes = search_horizon_hours * 60

    candidate = when
    for _ in range(max_minutes + 1):
        if is_heavy_vehicle_allowed(candidate, zone):
            return candidate
        candidate = candidate.replace(second=0, microsecond=0)  # normalise
        candidate = candidate + timedelta(minutes=step_minutes)  # type: ignore[name-defined]

    # Fallback: if no allowed time found within horizon, return the horizon end.
    return candidate


__all__ = [
    "MumbaiZone",
    "NoEntryWindow",
    "get_no_entry_windows",
    "is_heavy_vehicle_allowed",
    "next_allowed_entry_time",
]

