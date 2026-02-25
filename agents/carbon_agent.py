from __future__ import annotations

from dataclasses import dataclass

from core.routing.engine import RoutePlan


@dataclass(frozen=True)
class CarbonImpact:
    baseline_kg: float
    chosen_kg: float
    carbon_saved_kg: float


def _estimate_co2_for_route(route: RoutePlan, emission_factor_kg_per_km: float = 1.3) -> float:
    """
    Approximate CO2 emissions for a heavy truck route.

    For now, we use a simple linear model:
    - `emission_factor_kg_per_km` ~ 1.3 kg CO2 / km for loaded heavy trucks.
    """
    return route.total_distance_km * emission_factor_kg_per_km


def calculate_carbon_impact(
    *,
    baseline: RoutePlan,
    chosen: RoutePlan,
) -> CarbonImpact:
    """
    Compute carbon delta between an original (baseline) and chosen route.
    """
    baseline_kg = _estimate_co2_for_route(baseline)
    chosen_kg = _estimate_co2_for_route(chosen)
    carbon_saved_kg = max(0.0, baseline_kg - chosen_kg)
    return CarbonImpact(
        baseline_kg=baseline_kg,
        chosen_kg=chosen_kg,
        carbon_saved_kg=carbon_saved_kg,
    )


__all__ = ["CarbonImpact", "calculate_carbon_impact"]

