# Weather Integration Plan

This plan outlines how to incorporate weather data into the travel planning workflow.

## 1. Weather Service Implementation
- **Provider:** Use qweather（和风天气） API (`/weather/weatherInfo`).
- **Functionality:** Fetch current weather and 3-4 day forecasts for the destination city.

## 2. LangGraph Workflow Update
- **New Node:** `fetch_weather` node to be added after `collect_requirements`.
- **State Update:** Store weather data in the `TravelPlannerState`.

## 3. LLM Context Enrichment
- **Prompt Injection:** Pass the retrieved weather forecast into the LLM prompt.
- **Instructions:** Tell the LLM to:
    - Prioritize indoor activities (museums, malls) on rainy/snowy days.
    - Suggest outdoor parks or walking tours on sunny/clear days.
    - Mention expected temperatures in the "tips" section.

## 4. Response Display
- Include a high-level weather summary in the `TravelPlanResponse` so the frontend can display weather icons/info for each day.
