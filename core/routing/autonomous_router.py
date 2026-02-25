from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from agents.decision_agent import DecisionAgent, DelayAlert


@dataclass(frozen=True)
class AutonomousRoutingRequest:
    origin: str
    destination: str
    delay_probability: float
    primary_congestion: float
    event_time: datetime


class AutonomousRouter:
    """
    Thin orchestration layer that can be embedded in a higher-level
    LangGraph / CrewAI workflow. It takes structured alerts and delegates
    to the DecisionAgent.
    """

    def __init__(self, decision_agent: DecisionAgent) -> None:
        self._decision_agent = decision_agent

    async def handle(self, request: AutonomousRoutingRequest):
        alert = DelayAlert(
            origin=request.origin,
            destination=request.destination,
            delay_probability=request.delay_probability,
            alert_time=request.event_time,
            primary_congestion=request.primary_congestion,
        )
        return await self._decision_agent.handle_delay_alert(alert)


__all__ = [
    "AutonomousRouter",
    "AutonomousRoutingRequest",
]

