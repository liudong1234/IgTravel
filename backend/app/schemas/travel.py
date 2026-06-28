from pydantic import BaseModel, Field


class UserApiSettings(BaseModel):
    ai_provider: str | None = Field(default=None, examples=["deepseek"])
    ai_api_key: str | None = Field(default=None)
    ai_base_url: str | None = Field(default=None, examples=["https://api.deepseek.com"])
    ai_model: str | None = Field(default=None, examples=["deepseek-v4-pro"])
    amap_api_key: str | None = Field(default=None)


class TravelPlanRequest(BaseModel):
    destination: str = Field(..., min_length=1, examples=["Tokyo"])
    departure_city: str | None = Field(default=None, examples=["Shanghai"])
    start_date: str | None = Field(default=None, examples=["2026-10-01"])
    end_date: str | None = Field(default=None, examples=["2026-10-06"])
    travelers: int = Field(default=1, ge=1, le=20)
    budget: str | None = Field(default=None, examples=["mid-range"])
    interests: list[str] = Field(default_factory=list, examples=[["food", "history", "shopping"]])
    notes: str | None = Field(default=None)
    response_language: str = Field(default="en", examples=["zh-CN"])
    user_settings: UserApiSettings | None = None


class DayPlan(BaseModel):
    day: int
    title: str
    activities: list[str]


class TravelPlanResponse(BaseModel):
    summary: str
    itinerary: list[DayPlan]
    tips: list[str]
    assumptions: list[str]
