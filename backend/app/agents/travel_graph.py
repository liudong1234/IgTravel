import json
import re
from typing import Any, NotRequired, TypedDict

from langgraph.graph import END, StateGraph

from app.core.ai import create_chat_model
from app.core.errors import AppConfigError, ExternalServiceError
from app.schemas.travel import (
    Activity,
    DayPlan,
    RouteInfo,
    TravelPlanRequest,
    TravelPlanResponse,
    WeatherSummary,
)
from app.services.amap import AmapClient, GeoPoint, RouteMode
from app.services.weather import (
    CurrentWeather,
    DailyForecast,
    WeatherClient,
    filter_forecast_by_dates,
    forecast_for_itinerary_day,
    should_prefer_sheltered_transport,
    trip_day_count,
)


class TravelPlannerState(TypedDict):
    request: TravelPlanRequest
    assumptions: list[str]
    itinerary: list[DayPlan]
    tips: list[str]
    location_id: NotRequired[str | None]
    location_lat: NotRequired[float | None]
    location_lon: NotRequired[float | None]
    location_timezone: NotRequired[str | None]
    current_weather: NotRequired[CurrentWeather | None]
    daily_forecast: NotRequired[list[DailyForecast]]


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


async def resolve_location(state: TravelPlannerState) -> TravelPlannerState:
    request = state["request"]
    assumptions = list(state["assumptions"])

    try:
        weather_client = WeatherClient(user_settings=request.user_settings)
        city = await weather_client.lookup_city(request.destination)
    except AppConfigError:
        assumptions.append("Weather lookup skipped because QWEATHER_API_KEY is not configured.")
        return {
            **state,
            "assumptions": assumptions,
            "location_id": None,
            "location_lat": None,
            "location_lon": None,
            "location_timezone": None,
        }
    except ExternalServiceError as exc:
        assumptions.append(f"Weather location lookup failed: {exc}")
        return {
            **state,
            "assumptions": assumptions,
            "location_id": None,
            "location_lat": None,
            "location_lon": None,
            "location_timezone": None,
        }

    return {
        **state,
        "assumptions": assumptions,
        "location_id": city.id,
        "location_lat": city.lat,
        "location_lon": city.lon,
        "location_timezone": city.timezone,
    }


async def fetch_weather(state: TravelPlannerState) -> TravelPlannerState:
    location_id = state.get("location_id")
    if not location_id:
        return {**state, "current_weather": None, "daily_forecast": []}

    request = state["request"]
    assumptions = list(state["assumptions"])

    try:
        weather_client = WeatherClient(user_settings=request.user_settings)
        current = await weather_client.current_weather_by_location_id(location_id)
        trip_days = trip_day_count(request.start_date, request.end_date)
        forecast = await weather_client.daily_forecast(location_id, days=trip_days)
        # forecast = filter_forecast_by_dates(forecast, request.start_date, request.end_date)
    except (AppConfigError, ExternalServiceError) as exc:
        assumptions.append(f"Weather forecast unavailable: {exc}")
        return {**state, "assumptions": assumptions, "current_weather": None, "daily_forecast": []}

    return {
        **state,
        "assumptions": assumptions,
        "current_weather": current,
        "daily_forecast": forecast,
    }


def _weather_instructions(response_language: str) -> str:
    if response_language.lower().startswith("zh"):
        return (
            "根据天气预报优化每日安排：晴天优先安排户外景点；雨天安排博物馆、商场、水族馆、"
            "有室内区域的寺庙等；大雨或下雪天避免推荐长途徒步；根据气温建议穿衣；"
            "超过32°C时将下午活动尽量安排在室内；低于5°C时缩短户外停留；"
            "安排摄影或观景时参考日出日落时间。"
        )
    return (
        "Optimize each day using the weather forecast: prioritize outdoor attractions on sunny days; "
        "schedule museums, malls, aquariums, and temples with indoor areas on rainy days; "
        "avoid long hiking routes during heavy rain or snow; mention clothing based on temperature; "
        "when temperature exceeds 32°C, prefer indoor activities in the afternoon; "
        "when temperature falls below 5°C, recommend shorter outdoor stays; "
        "use sunrise and sunset times when arranging photography or scenic viewpoints."
    )


def _format_weather_context(
    destination: str,
    current_weather: CurrentWeather | None,
    daily_forecast: list[DailyForecast],
    response_language: str,
) -> str:
    if current_weather is None and not daily_forecast:
        return ""

    if response_language.lower().startswith("zh"):
        lines = ["目的地天气预报：", destination]
        if current_weather is not None:
            lines.extend(
                [
                    "",
                    "当前天气",
                    f"{current_weather.temperature:.0f}°C（体感 {current_weather.feels_like:.0f}°C）",
                    current_weather.weather,
                ]
            )
        if daily_forecast:
            lines.append("")
            lines.append("逐日预报")
            for day in daily_forecast:
                lines.append(f"{day.fx_date}  {day.text_day}  {day.temp_min}~{day.temp_max}°C")
                if day.sunrise and day.sunset:
                    lines.append(f"  日出 {day.sunrise} / 日落 {day.sunset}")
        return "\n".join(lines)

    lines = ["Weather forecast for the trip:", destination]
    if current_weather is not None:
        lines.extend(
            [
                "",
                "Current weather",
                f"{current_weather.temperature:.0f}°C (feels like {current_weather.feels_like:.0f}°C)",
                current_weather.weather,
            ]
        )
    if daily_forecast:
        lines.append("")
        lines.append("Daily forecast")
        for day in daily_forecast:
            lines.append(f"{day.fx_date}  {day.text_day}  {day.temp_min}~{day.temp_max}°C")
            if day.sunrise and day.sunset:
                lines.append(f"  Sunrise {day.sunrise} / Sunset {day.sunset}")
    return "\n".join(lines)


def _build_planning_prompt(
    request: TravelPlanRequest,
    *,
    current_weather: CurrentWeather | None = None,
    daily_forecast: list[DailyForecast] | None = None,
) -> str:
    payload = request.model_dump()
    weather_context = _format_weather_context(
        request.destination,
        current_weather,
        daily_forecast or [],
        request.response_language,
    )
    weather_block = ""
    if weather_context:
        weather_block = (
            f"\n\n{weather_context}\n\n{_weather_instructions(request.response_language)}\n"
        )

    return (
        "Create a practical travel itinerary as strict JSON only. "
        "Return this shape exactly: "
        '{"summary":"...","itinerary":[{"day":1,"title":"...",'
        '"activities":["Place name: specific activity guidance"]}],"tips":["..."]}. '
        "Use 3 days when dates are missing. Keep each activity grounded in a real named place "
        "inside the destination so a map geocoder can resolve it. "
        "Use an ASCII colon after the place name in every activity. "
        f"Write every user-facing value in this language: {request.response_language}. "
        "Do not include markdown fences or extra text."
        f"{weather_block}\n\n"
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


def _parse_single_activity(activity_str: str) -> Activity:
    parts = re.split(r"[:\-：]", activity_str, maxsplit=1)
    if len(parts) == 2:
        location = parts[0].strip()
        description = parts[1].strip()
    else:
        full_str = activity_str.strip()
        if len(full_str) <= 40:
            location = full_str
            description = full_str
        else:
            location = full_str[:40]
            description = full_str
    return Activity(location=location, description=description)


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

        activity_objs = [_parse_single_activity(act) for act in clean_activities]

        plans.append(
            DayPlan(
                day=int(raw_day.get("day") or index),
                title=str(raw_day.get("title") or f"Day {index}"),
                activities=activity_objs,
            )
        )
    return plans


async def generate_ai_itinerary(state: TravelPlannerState) -> TravelPlannerState:
    request = state["request"]
    chat_model = create_chat_model(user_settings=request.user_settings)
    prompt = _build_planning_prompt(
        request,
        current_weather=state.get("current_weather"),
        daily_forecast=state.get("daily_forecast") or [],
    )
    response = await chat_model.ainvoke(prompt)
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


def _place_query(destination: str, location: str) -> str:
    return f"{destination} {location}"


def _is_chinese_language(language: str) -> bool:
    return language.lower().startswith("zh")


async def _geocode_activity(
    amap: AmapClient,
    cache: dict[str, GeoPoint],
    destination: str,
    location: str,
) -> GeoPoint:
    query = _place_query(destination, location)
    if query not in cache:
        cache[query] = await amap.geocode(query, city=destination)
    return cache[query]


async def _route_between_activities(
    amap: AmapClient,
    act_curr: Activity,
    act_next: Activity,
    *,
    city: str,
    prefer_sheltered: bool,
) -> RouteInfo:
    origin = GeoPoint(name=act_curr.location, lon=act_curr.lon, lat=act_curr.lat)
    destination = GeoPoint(name=act_next.location, lon=act_next.lon, lat=act_next.lat)

    if prefer_sheltered:
        sheltered_modes: list[RouteMode] = ["transit", "driving"]
        for mode in sheltered_modes:
            try:
                route = await amap.route(origin, destination, mode=mode, city=city)
                return RouteInfo(
                    mode=route.mode,
                    distance_meters=route.distance_meters,
                    duration_minutes=route.duration_minutes,
                    polyline=route.polyline,
                )
            except ExternalServiceError:
                continue

    route = await amap.get_adaptive_route(origin, destination, city=city)
    return RouteInfo(
        mode=route.mode,
        distance_meters=route.distance_meters,
        duration_minutes=route.duration_minutes,
        polyline=route.polyline,
    )


async def enrich_routes(state: TravelPlannerState) -> TravelPlannerState:
    request = state["request"]
    amap = AmapClient(user_settings=request.user_settings)
    cache: dict[str, GeoPoint] = {}
    assumptions = list(state["assumptions"])
    enriched_days: list[DayPlan] = []
    daily_forecast = state.get("daily_forecast") or []
    current_weather = state.get("current_weather")

    for day in state["itinerary"]:
        day_forecast = forecast_for_itinerary_day(day.day, daily_forecast, request.start_date)
        prefer_sheltered = should_prefer_sheltered_transport(day_forecast, current_weather)

        activities = [
            Activity(
                location=act.location,
                description=act.description,
                lat=act.lat,
                lon=act.lon,
                route_to_next=act.route_to_next,
            )
            for act in day.activities
        ]

        for act in activities:
            try:
                point = await _geocode_activity(amap, cache, request.destination, act.location)
                act.lon = point.lon
                act.lat = point.lat
            except AppConfigError:
                raise
            except ExternalServiceError as exc:
                assumptions.append(str(exc))
                continue

        for i in range(len(activities) - 1):
            act_curr = activities[i]
            act_next = activities[i + 1]

            if (
                act_curr.lon is not None
                and act_curr.lat is not None
                and act_next.lon is not None
                and act_next.lat is not None
            ):
                try:
                    act_curr.route_to_next = await _route_between_activities(
                        amap,
                        act_curr,
                        act_next,
                        city=request.destination,
                        prefer_sheltered=prefer_sheltered,
                    )
                except AppConfigError:
                    raise
                except ExternalServiceError as exc:
                    assumptions.append(str(exc))
                    continue

        if prefer_sheltered:
            if _is_chinese_language(request.response_language):
                assumptions.append(f"第 {day.day} 天因天气原因，路线优先选择公共交通或驾车。")
            else:
                assumptions.append(
                    f"Day {day.day} routes prefer transit or driving due to weather conditions."
                )

        enriched_days.append(
            DayPlan(
                day=day.day,
                title=day.title,
                activities=activities,
            )
        )

    return {**state, "itinerary": enriched_days, "assumptions": assumptions}


def _weather_tips(
    daily_forecast: list[DailyForecast],
    response_language: str,
) -> list[str]:
    if not daily_forecast:
        return []

    tips: list[str] = []
    hot_days = [day for day in daily_forecast if day.temp_max >= 32]
    cold_days = [day for day in daily_forecast if day.temp_min <= 5]
    rainy_days = [
        day
        for day in daily_forecast
        if "雨" in day.text_day or "rain" in day.text_day.lower()
    ]

    if _is_chinese_language(response_language):
        if hot_days:
            dates = "、".join(day.fx_date for day in hot_days)
            tips.append(f"{dates} 气温较高，建议穿轻薄透气衣物，午后尽量安排室内活动。")
        if cold_days:
            dates = "、".join(day.fx_date for day in cold_days)
            tips.append(f"{dates} 气温较低，建议多层保暖并缩短户外停留。")
        if rainy_days:
            dates = "、".join(day.fx_date for day in rainy_days)
            tips.append(f"{dates} 可能有雨，请携带雨具并优先安排室内景点。")
    else:
        if hot_days:
            dates = ", ".join(day.fx_date for day in hot_days)
            tips.append(
                f"High temperatures expected on {dates}; pack light clothing and favor indoor plans in the afternoon."
            )
        if cold_days:
            dates = ", ".join(day.fx_date for day in cold_days)
            tips.append(
                f"Cold weather expected on {dates}; dress in layers and keep outdoor segments shorter."
            )
        if rainy_days:
            dates = ", ".join(day.fx_date for day in rainy_days)
            tips.append(
                f"Rain is likely on {dates}; bring rain gear and prioritize indoor attractions."
            )

    return tips


def finalize_tips(state: TravelPlannerState) -> TravelPlannerState:
    request = state["request"]
    tips = list(state["tips"])
    tips.extend(_weather_tips(state.get("daily_forecast") or [], request.response_language))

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


def _build_weather_summary(daily_forecast: list[DailyForecast]) -> list[WeatherSummary]:
    return [
        WeatherSummary(
            date=day.fx_date,
            condition=day.text_day,
            icon=day.icon_day,
            min_temp=day.temp_min,
            max_temp=day.temp_max,
            precip=day.precip,
            humidity=day.humidity,
        )
        for day in daily_forecast
    ]


def build_graph():
    graph = StateGraph(TravelPlannerState)
    graph.add_node("collect_requirements", collect_requirements)
    graph.add_node("resolve_location", resolve_location)
    graph.add_node("fetch_weather", fetch_weather)
    graph.add_node("generate_ai_itinerary", generate_ai_itinerary)
    graph.add_node("enrich_routes", enrich_routes)
    graph.add_node("finalize_tips", finalize_tips)

    graph.set_entry_point("collect_requirements")
    graph.add_edge("collect_requirements", "resolve_location")
    graph.add_edge("resolve_location", "fetch_weather")
    graph.add_edge("fetch_weather", "generate_ai_itinerary")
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
        weather=_build_weather_summary(result.get("daily_forecast") or []),
    )
