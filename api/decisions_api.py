from __future__ import annotations

from fastapi import APIRouter, HTTPException


router = APIRouter(prefix="/decisions", tags=["decisions"])

_PENDING_DECISIONS: set[str] = set()


@router.post("/{decision_id}/approve")
async def approve_decision(decision_id: str) -> dict[str, str]:
  """
  Placeholder approval endpoint for dashboard actions.

  In a full implementation this would signal the dispatcher /
  financial guardrail to proceed with a high-cost route.
  """
  _PENDING_DECISIONS.discard(decision_id)
  return {"status": "approved", "decision_id": decision_id}


@router.post("/{decision_id}/deny")
async def deny_decision(decision_id: str) -> dict[str, str]:
  _PENDING_DECISIONS.discard(decision_id)
  return {"status": "denied", "decision_id": decision_id}


__all__ = ["router"]

