from fastapi import APIRouter

from app.agents.travel_graph import run_travel_planner
from app.schemas.travel import TravelPlanRequest, TravelPlanResponse

router = APIRouter(prefix="/travel", tags=["travel"])


@router.post("/plan", response_model=TravelPlanResponse)
async def create_travel_plan(payload: TravelPlanRequest) -> TravelPlanResponse:
    return await run_travel_planner(payload)

