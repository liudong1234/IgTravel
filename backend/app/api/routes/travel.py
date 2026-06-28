from fastapi import APIRouter, HTTPException

from app.agents.travel_graph import run_travel_planner
from app.core.errors import AppConfigError, ExternalServiceError
from app.schemas.travel import TravelPlanRequest, TravelPlanResponse

router = APIRouter(prefix="/travel", tags=["travel"])


@router.post("/plan", response_model=TravelPlanResponse)
async def create_travel_plan(payload: TravelPlanRequest) -> TravelPlanResponse:
    try:
        return await run_travel_planner(payload)
    except AppConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ExternalServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
