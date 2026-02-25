from __future__ import annotations

import asyncio
from datetime import datetime, time
from typing import Any, Dict, List

import httpx


BASE_URL = "http://localhost:8000"


async def force_high_congestion(client: httpx.AsyncClient) -> None:
    """
    Drive the Chaos Monkey until congestion is high (>= 0.9).
    """
    for _ in range(10):
        await client.post(f"{BASE_URL}/mock-port/chaos")
        resp = await client.get(f"{BASE_URL}/mock-port/containers")
        resp.raise_for_status()
        containers = resp.json()
        levels = [c["current_congestion_level"] for c in containers]
        if levels and max(levels) >= 0.9:
            return
    raise RuntimeError("Failed to reach high congestion via Chaos Monkey")


def _today_at(hour: int, minute: int) -> datetime:
    now = datetime.now()
    return datetime(
        year=now.year,
        month=now.month,
        day=now.day,
        hour=hour,
        minute=minute,
        second=0,
        microsecond=0,
    )


async def run_single_shipment(client: httpx.AsyncClient) -> Dict[str, Any]:
    """
    Trigger both dispatch and decision flows for a single shipment.
    """
    # 1) Dispatch at 18:00 IST, in RTO window.
    planned_departure = _today_at(18, 0)
    dispatch_resp = await client.post(
        f"{BASE_URL}/dispatch",
        json={
            "origin": "JNPT",
            "destination": "Bhiwandi Warehouse",
            "planned_departure_time": planned_departure.isoformat(),
            "is_monsoon": True,
        },
    )
    dispatch_resp.raise_for_status()
    dispatch_payload = dispatch_resp.json()

    # 2) Decision agent with high delay prob + congestion.
    decide_resp = await client.post(
        f"{BASE_URL}/decide",
        json={
            "origin": "JNPT",
            "destination": "Bhiwandi Warehouse",
            "delay_probability": 0.95,
            "primary_congestion": 0.9,
        },
    )
    decide_resp.raise_for_status()
    decision = decide_resp.json()

    return {"dispatch": dispatch_payload, "decision": decision}


async def main() -> None:
    """
    Mumbai Monsoon stress test:

    - Forces high congestion.
    - Assumes monsoon conditions.
    - Fires 5 concurrent shipment requests at 18:00.
    - Verifies Atal Setu routing and carbon savings.
    """
    async with httpx.AsyncClient() as client:
        await force_high_congestion(client)

        tasks: List[asyncio.Task[Dict[str, Any]]] = [
            asyncio.create_task(run_single_shipment(client)) for _ in range(5)
        ]
        results = await asyncio.gather(*tasks)

    # Basic assertions on first result as representative.
    first = results[0]
    dispatch = first["dispatch"]
    decision = first["decision"]

    # 1. Agent should not keep 18:00 as departure; expect ~21:01.
    alt = dispatch.get("alternative_route") or {}
    scheduled_departure = alt.get("departure_time")
    if not scheduled_departure:
        raise AssertionError("No alternative route scheduled by dispatcher.")

    dep_time = datetime.fromisoformat(scheduled_departure).time()
    if not (dep_time.hour == 21 and dep_time.minute == 1):
        raise AssertionError(f"Expected departure at ~21:01, got {dep_time}.")

    # 2. Atal Setu should be preferred under heavy congestion.
    options = decision.get("options_summary", [])
    atal_descriptions = [
        o for o in options if "Atal Setu (MTHL)" in o.get("description", "")
    ]
    if not atal_descriptions:
        raise AssertionError("Atal Setu (MTHL) was not considered as a route option.")

    # Ensure chosen strategy aligns with an Atal Setu-backed option.
    chosen_strategy = decision.get("chosen_strategy")
    chosen_option = next(
        (o for o in options if o.get("strategy") == chosen_strategy), None
    )
    if not chosen_option or "Atal Setu (MTHL)" not in chosen_option.get(
        "description", ""
    ):
        raise AssertionError(
            f"Chosen strategy {chosen_strategy} does not correspond to Atal Setu route."
        )

    # 3. Carbon savings should be positive under reduced idling.
    carbon_saved = float(decision.get("carbon_saved_kg", 0.0))
    if carbon_saved <= 0:
        raise AssertionError("Expected positive carbon_saved_kg, got {carbon_saved}.")

    print("✅ Mumbai Monsoon simulation passed for 5 concurrent shipments.")


if __name__ == "__main__":
    asyncio.run(main())

