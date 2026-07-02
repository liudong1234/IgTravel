# Weather Integration Plan

This plan outlines how to incorporate QWeather data into the travel planning workflow.

---

## 1. Weather Service Implementation

### Provider

Use **QWeather (和风天气) API**.

Official documentation:
https://dev.qweather.com/en/docs/

### Recommended API Flow

QWeather does not recommend querying weather directly by city name.

Instead:

```
Destination City
      │
      ▼
GeoAPI City Lookup
      │
      ▼
Location ID
      │
      ├──────────────► Current Weather API
      │
      └──────────────► Daily Forecast API (3d / 7d)
```

### Step 1. Resolve destination into LocationID

API:

```
GET /v2/city/lookup
```

Input

- city name
- country (optional)
- adm (province/state)

Output

- LocationID
- latitude
- longitude
- timezone
- country
- adm1
- adm2

The returned LocationID should be cached and reused for all subsequent weather requests.

---

### Step 2. Fetch current weather

Endpoint

```
GET /v7/weather/now
```

Store:

- temperature
- feelsLike
- text
- icon
- humidity
- windDir
- windScale
- visibility

This provides the weather at itinerary generation time.

---

### Step 3. Fetch daily forecast

Endpoint

```
GET /v7/weather/3d
```

(or `/v7/weather/7d` if trip >3 days)

Important fields:

- fxDate
- textDay
- textNight
- iconDay
- tempMax
- tempMin
- precip
- humidity
- windDirDay
- windScaleDay
- sunrise
- sunset

Only keep forecast days overlapping the travel dates.

---

### Optional

For rainy destinations or city walking tours:

```
GET /v7/weather/24h
```

Hourly forecast can improve recommendations for:

- museum vs outdoor scheduling
- morning vs afternoon activities

---

## 2. LangGraph Workflow Update

New node:

```
collect_requirements
        │
        ▼
resolve_location
        │
        ▼
fetch_weather
        │
        ▼
plan_itinerary
```

### resolve_location

Input

```
destination = "Kyoto"
```

Output

```
location_id
timezone
lat
lon
```

### fetch_weather

Fetch:

- current weather
- daily forecast

Update `TravelPlannerState`.

Example:

```python
class TravelPlannerState(TypedDict):
    ...
    location_id: str

    current_weather: dict

    daily_forecast: list[dict]
```

---

## 3. LLM Context Enrichment

Inject structured weather information into the planner prompt.

Example:

```
Current Weather

Tokyo
26°C
Cloudy

Forecast

2026-07-01
Sunny
22~31°C

2026-07-02
Rain
24~28°C

2026-07-03
Heavy Rain
23~27°C
```

Prompt instructions:

- Prioritize outdoor attractions on sunny days.
- Schedule museums, shopping malls, aquariums, temples with indoor areas on rainy days.
- Avoid recommending long hiking routes during heavy rain or snow.
- Mention temperatures when suggesting clothing.
- If temperature exceeds 32°C, recommend indoor activities during the afternoon.
- If temperature falls below 5°C, recommend shorter outdoor stays.
- Mention sunrise/sunset when arranging photography or scenic viewpoints.

---

## 4. TravelPlanResponse

Add a weather summary for frontend rendering.

Example:

```python
class WeatherSummary(BaseModel):
    date: str

    condition: str

    icon: str

    min_temp: int

    max_temp: int

class TravelPlanResponse(BaseModel):
    ...
    weather: list[WeatherSummary]
```

Frontend can render:

☀️  Jul 1   22~31°C

🌧️ Jul 2   24~28°C

🌧️ Jul 3   23~27°C

without additional API calls.

---

## 5. Engineering Best Practices

### Cache Location IDs

City lookup results rarely change.

Recommended cache:

- Redis
- Local DB

TTL:

- 30 days or longer

---

### Cache Weather Responses

Weather APIs are rate-limited.

Recommended TTL:

Current weather

- 10–15 minutes

Daily forecast

- 1 hour

---

### Graceful Fallback

If weather retrieval fails:

- Continue itinerary generation.
- Do not fail the planning workflow.
- Omit weather summary.
- Skip weather-aware activity optimization.

---

## 6. API Endpoints Summary

| Purpose | Endpoint |
|----------|----------|
| Resolve city | `/v2/city/lookup` |
| Current weather | `/v7/weather/now` |
| 3-day forecast | `/v7/weather/3d` |
| 7-day forecast | `/v7/weather/7d` |
| 24-hour forecast (optional) | `/v7/weather/24h` |

Recommended implementation sequence:

```
City Name
    │
    ▼
GeoAPI Lookup
    │
    ▼
LocationID
    │
    ├────────► Weather Now
    │
    └────────► Weather Daily Forecast
                    │
                    ▼
TravelPlannerState
                    │
                    ▼
LLM Prompt
                    │
                    ▼
Weather-aware Itinerary
```