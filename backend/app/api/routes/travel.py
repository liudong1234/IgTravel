from fastapi import APIRouter, HTTPException, Query

from app.agents.travel_graph import run_travel_planner
from app.core.errors import AppConfigError, ExternalServiceError
from app.schemas.travel import TravelPlanRequest, TravelPlanResponse, UserApiSettings
from app.services.amap import AmapClient

router = APIRouter(prefix="/travel", tags=["travel"])


@router.get("/suggestions")
async def get_suggestions(
    q: str = Query(..., min_length=1),
    city: str | None = None,
    amap_key: str | None = None,
) -> list[dict[str, str]]:
    try:
        # Create a minimal user settings object if a key is provided
        user_settings = UserApiSettings(amap_api_key=amap_key) if amap_key else None
        amap = AmapClient(user_settings=user_settings)
        return await amap.search_places(q, city)
    except AppConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ExternalServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/plan", response_model=TravelPlanResponse)
async def create_travel_plan(payload: TravelPlanRequest) -> TravelPlanResponse:
    try:
        return await run_travel_planner(payload)
    except AppConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ExternalServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
