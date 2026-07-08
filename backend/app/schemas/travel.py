from pydantic import BaseModel, Field


class UserApiSettings(BaseModel):
    ai_provider: str | None = Field(default=None, examples=["deepseek"])
    ai_api_key: str | None = Field(default=None)
    ai_base_url: str | None = Field(default=None, examples=["https://api.deepseek.com"])
    ai_model: str | None = Field(default=None, examples=["deepseek-v4-pro"])
    amap_api_key: str | None = Field(default=None)
    qweather_api_key: str | None = Field(default=None)
    qweather_api_host: str | None = Field(default=None)


class TravelPlanRequest(BaseModel):
    destination: str = Field(..., min_length=1, examples=["Shanghai"])
    departure_city: str | None = Field(default=None, examples=["Beijing"])
    start_date: str | None = Field(default=None, examples=["2026-10-01"])
    end_date: str | None = Field(default=None, examples=["2026-10-06"])
    travelers: int = Field(default=1, ge=1, le=20)
    budget: str | None = Field(default=None, examples=["mid-range"])
    interests: list[str] = Field(default_factory=list, examples=[["food", "history", "shopping"]])
    notes: str | None = Field(default=None)
    response_language: str = Field(default="en", examples=["zh-CN"])
    user_settings: UserApiSettings | None = None


class RouteInfo(BaseModel):
    mode: str = Field(..., examples=["walking"])
    distance_meters: int = Field(..., ge=0, examples=[1500])
    duration_minutes: int = Field(..., ge=0, examples=[20])
    polyline: str | None = Field(default=None, examples=["121.490317,31.240483;121.492,31.227"])


class Activity(BaseModel):
    location: str = Field(..., examples=["The Bund"])
    description: str = Field(..., examples=["riverside walk"])
    lat: float | None = Field(default=None, examples=[31.240483])
    lon: float | None = Field(default=None, examples=[121.490317])
    route_to_next: RouteInfo | None = Field(default=None)


class DayPlan(BaseModel):
    day: int
    title: str
    activities: list[Activity]


class WeatherSummary(BaseModel):
    date: str
    condition: str
    icon: str
    min_temp: int
    max_temp: int
    precip: float = Field(default=0.0)
    humidity: int = Field(default=0)


class TravelPlanResponse(BaseModel):
    summary: str
    itinerary: list[DayPlan]
    tips: list[str]
    assumptions: list[str]
    weather: list[WeatherSummary] = Field(default_factory=list)
