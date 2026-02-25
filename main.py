from __future__ import annotations

from datetime import datetime

import httpx
from fastapi import FastAPI
from pydantic import BaseModel

from api.mock_port.vessel_api import router as mock_port_router
from api.trucking_fleet_mock import router as trucking_router
from api.websocket_manager import router as websocket_router
from api.decisions_api import router as decisions_router
from api.system_api import router as system_router
from agents.predictor_agent import PredictorAgent
from agents.dispatcher_agent import DispatcherAgent, RouteRequest
from agents.decision_agent import DecisionAgent, DelayAlert
from core.routing.mumbai_rto_logic import MumbaiZone
from core.routing.engine import RoutePreference, find_optimal_path


app = FastAPI(title="MumbAI-Logistics", version="0.1.0")

app.include_router(mock_port_router)
app.include_router(trucking_router)
app.include_router(websocket_router)
app.include_router(decisions_router)
app.include_router(system_router)


class DispatchRequestBody(BaseModel):
    origin: str
    destination: str
    planned_departure_time: datetime
    is_monsoon: bool = False


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/predict-delay")
async def predict_delay(is_monsoon: bool = False) -> dict[str, float]:
    """
    Convenience endpoint to query the predictive engine directly.
    """
    async with httpx.AsyncClient() as client:
        predictor = PredictorAgent(
            base_url="http://localhost:8000",
            rto_zone=MumbaiZone.GREATER_MUMBAI,
            is_monsoon=is_monsoon,
            http_client=client,
        )
        containers = await predictor.fetch_containers()
        score = predictor.calculate_delay_probability(containers=containers, now=datetime.utcnow())
        return {"delay_probability": score}


@app.post("/dispatch")
async def dispatch_route(body: DispatchRequestBody) -> dict:
    """
    Orchestrate predictor and dispatcher agents to decide on rerouting.
    """
    async with httpx.AsyncClient() as client:
        predictor = PredictorAgent(
            base_url="http://localhost:8000",
            rto_zone=MumbaiZone.GREATER_MUMBAI,
            is_monsoon=body.is_monsoon,
            http_client=client,
        )
        dispatcher = DispatcherAgent(predictor=predictor, rto_zone=MumbaiZone.GREATER_MUMBAI)

        route = RouteRequest(
            origin=body.origin,
            destination=body.destination,
            planned_departure_time=body.planned_departure_time,
        )
        decision = await dispatcher.evaluate_and_dispatch(route=route, now=datetime.utcnow())
        return decision


class DecisionRequestBody(BaseModel):
    origin: str
    destination: str
    delay_probability: float
    primary_congestion: float = 0.5


@app.post("/decide")
async def decide(body: DecisionRequestBody) -> dict:
    """
    End-to-end decision endpoint that exercises the DecisionAgent.
    """
    async with httpx.AsyncClient() as client:
        decision_agent = DecisionAgent(
            trucking_base_url="http://localhost:8000",
            http_client=client,
        )
        alert = DelayAlert(
            origin=body.origin,
            destination=body.destination,
            delay_probability=body.delay_probability,
            alert_time=datetime.utcnow(),
            primary_congestion=body.primary_congestion,
        )
        decision_log = await decision_agent.handle_delay_alert(alert)
        return decision_log.model_json_dict()


__all__ = ["app"]

