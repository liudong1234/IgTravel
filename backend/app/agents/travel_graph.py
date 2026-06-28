import json
import re
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.core.ai import create_chat_model
from app.core.errors import AppConfigError, ExternalServiceError
from app.schemas.travel import DayPlan, TravelPlanRequest, TravelPlanResponse
from app.services.amap import AmapClient, GeoPoint


class TravelPlannerState(TypedDict):
    request: TravelPlanRequest
    assumptions: list[str]
    itinerary: list[DayPlan]
    tips: list[str]


def collect_requirements(state: TravelPlannerState) -> TravelPlannerState:
    request = state["request"]
    assumptions: list[str] = []

    if request.start_date is None or request.end_date is None:
        assumptions.append("Dates were not fully specified, so the draft uses a flexible 3-day plan.")
    if request.budget is None:
        assumptions.append("Budget was not specified, so the draft assumes a mid-range trip.")
    if not request.interests:
        assumptions.append("Interests were not specified, so the draft balances food, landmarks, and rest.")

    return {**state, "assumptions": assumptions}


def _build_planning_prompt(request: TravelPlanRequest) -> str:
    payload = request.model_dump()
    return (
        "Create a practical travel itinerary as strict JSON only. "
        "Return this shape exactly: "
        '{"summary":"...","itinerary":[{"day":1,"title":"...",'
        '"activities":["Place name: specific activity guidance"]}],"tips":["..."]}. '
        "Use 3 days when dates are missing. Keep each activity grounded in a real named place "
        "inside the destination so a map geocoder can resolve it. "
        "Use an ASCII colon after the place name in every activity. "
        f"Write every user-facing value in this language: {request.response_language}. "
        "Do not include markdown fences or extra text.\n\n"
        f"Trip request JSON: {json.dumps(payload, ensure_ascii=False)}"
    )


def _extract_json_object(content: str) -> dict[str, Any]:
    trimmed = content.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", trimmed, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        trimmed = fenced.group(1).strip()

    try:
        parsed = json.loads(trimmed)
    except json.JSONDecodeError:
        start = trimmed.find("{")
        end = trimmed.rfind("}")
        if start < 0 or end <= start:
            raise
        parsed = json.loads(trimmed[start : end + 1])

    if not isinstance(parsed, dict):
        raise ValueError("AI response JSON must be an object.")
    return parsed


def _parse_day_plans(payload: dict[str, Any]) -> list[DayPlan]:
    itinerary = payload.get("itinerary")
    if not isinstance(itinerary, list) or not itinerary:
        raise ValueError("AI response must include a non-empty itinerary list.")

    plans: list[DayPlan] = []
    for index, raw_day in enumerate(itinerary, start=1):
        if not isinstance(raw_day, dict):
            raise ValueError("Each itinerary item must be an object.")
        activities = raw_day.get("activities")
        if not isinstance(activities, list) or not activities:
            raise ValueError("Each itinerary day must include activities.")

        clean_activities = [str(activity).strip() for activity in activities if str(activity).strip()]
        if not clean_activities:
            raise ValueError("Each itinerary day must include non-empty activities.")

        plans.append(
            DayPlan(
                day=int(raw_day.get("day") or index),
                title=str(raw_day.get("title") or f"Day {index}"),
                activities=clean_activities,
            )
        )
    return plans


async def generate_ai_itinerary(state: TravelPlannerState) -> TravelPlannerState:
    request = state["request"]
    chat_model = create_chat_model(user_settings=request.user_settings)
    response = await chat_model.ainvoke(_build_planning_prompt(request))
    content = response.content if isinstance(response.content, str) else str(response.content)

    try:
        payload = _extract_json_object(content)
        itinerary = _parse_day_plans(payload)
    except (ValueError, json.JSONDecodeError) as exc:
        raise ExternalServiceError(f"AI provider returned an invalid itinerary: {exc}") from exc

    tips = payload.get("tips")
    return {
        **state,
        "itinerary": itinerary,
        "tips": [str(tip) for tip in tips] if isinstance(tips, list) else [],
    }


def _activity_label(activity: str) -> str:
    label = re.split(r"[:\-]", activity, maxsplit=1)[0].strip()
    if not label or len(label) > 40:
        label = activity.strip()[:40]
    return label


def _place_query(destination: str, activity: str) -> str:
    return f"{destination} {_activity_label(activity)}"


def _is_chinese_language(language: str) -> bool:
    return language.lower().startswith("zh")


async def _geocode_activity(
    amap: AmapClient,
    cache: dict[str, GeoPoint],
    destination: str,
    activity: str,
) -> GeoPoint:
    query = _place_query(destination, activity)
    if query not in cache:
        cache[query] = await amap.geocode(query, city=destination)
    return cache[query]


async def enrich_routes(state: TravelPlannerState) -> TravelPlannerState:
    request = state["request"]
    amap = AmapClient(user_settings=request.user_settings)
    cache: dict[str, GeoPoint] = {}
    assumptions = list(state["assumptions"])
    enriched_days: list[DayPlan] = []

    for day in state["itinerary"]:
        activities = list(day.activities)
        route_notes: list[str] = []

        for origin_text, destination_text in zip(activities, activities[1:]):
            try:
                origin = await _geocode_activity(amap, cache, request.destination, origin_text)
                destination = await _geocode_activity(amap, cache, request.destination, destination_text)
                route = await amap.route(origin, destination, mode="walking")
            except AppConfigError:
                raise
            except ExternalServiceError as exc:
                assumptions.append(str(exc))
                continue

            distance_km = route.distance_meters / 1000
            if _is_chinese_language(request.response_language):
                route_notes.append(
                    "路线参考："
                    f"{_activity_label(origin_text)} -> {_activity_label(destination_text)}，"
                    f"步行约 {distance_km:.1f} 公里 / {route.duration_minutes} 分钟。"
                )
            else:
                route_notes.append(
                    "Route reference: "
                    f"{_activity_label(origin_text)} -> {_activity_label(destination_text)}, "
                    f"walk about {distance_km:.1f} km / {route.duration_minutes} min."
                )

        enriched_days.append(
            DayPlan(
                day=day.day,
                title=day.title,
                activities=[*activities, *route_notes] if route_notes else activities,
            )
        )

    return {**state, "itinerary": enriched_days, "assumptions": assumptions}


def finalize_tips(state: TravelPlannerState) -> TravelPlannerState:
    request = state["request"]
    tips = list(state["tips"])
    if _is_chinese_language(request.response_language):
        tips.extend(
            [
                f"预订前确认 {request.destination} 的开放时间和预约规则。",
                "尽量把相邻景点安排在同一天，减少通勤时间。",
            ]
        )
    else:
        tips.extend(
            [
                f"Confirm opening hours and reservation rules for {request.destination} before booking.",
                "Group nearby sights on the same day to reduce transit time.",
            ]
        )
    return {**state, "tips": tips}


def build_graph():
    graph = StateGraph(TravelPlannerState)
    graph.add_node("collect_requirements", collect_requirements)
    graph.add_node("generate_ai_itinerary", generate_ai_itinerary)
    graph.add_node("enrich_routes", enrich_routes)
    graph.add_node("finalize_tips", finalize_tips)

    graph.set_entry_point("collect_requirements")
    graph.add_edge("collect_requirements", "generate_ai_itinerary")
    graph.add_edge("generate_ai_itinerary", "enrich_routes")
    graph.add_edge("enrich_routes", "finalize_tips")
    graph.add_edge("finalize_tips", END)
    return graph.compile()


travel_planner_graph = build_graph()


async def run_travel_planner(request: TravelPlanRequest) -> TravelPlanResponse:
    initial_state: TravelPlannerState = {
        "request": request,
        "assumptions": [],
        "itinerary": [],
        "tips": [],
    }
    result = await travel_planner_graph.ainvoke(initial_state)

    summary = (
        f"{request.destination} 旅行计划，适合 {request.travelers} 位旅行者。"
        if _is_chinese_language(request.response_language)
        else f"Travel plan for {request.travelers} traveler(s) visiting {request.destination}."
    )

    return TravelPlanResponse(
        summary=summary,
        itinerary=result["itinerary"],
        tips=result["tips"],
        assumptions=result["assumptions"],
    )
