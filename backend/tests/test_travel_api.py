from dataclasses import dataclass

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from app.main import app
from app.services.amap import GeoPoint, RouteSummary
from app.services.weather import CityInfo, CurrentWeather, DailyForecast


@dataclass
class FakeWeatherClient:
    async def lookup_city(self, city: str) -> CityInfo:
        return CityInfo(
            id="101020100",
            name="Shanghai",
            adm1="Shanghai",
            adm2="Shanghai",
            country="China",
            lon=121.47,
            lat=31.23,
            timezone="Asia/Shanghai",
        )

    async def current_weather_by_location_id(self, location_id: str) -> CurrentWeather:
        return CurrentWeather(
            location=location_id,
            temperature=26,
            feels_like=28,
            weather="Cloudy",
            icon="101",
            wind_dir="SE",
            wind_scale="2",
            humidity=70,
            precip=0,
            pressure=1012,
            visibility=15,
            obs_time="2026-07-01T10:00+08:00",
        )

    async def daily_forecast(self, location_id: str, *, days: int = 3) -> list[DailyForecast]:
        return [
            DailyForecast(
                fx_date="2026-07-01",
                text_day="Sunny",
                text_night="Clear",
                icon_day="100",
                temp_max=31,
                temp_min=22,
                precip=0,
                humidity=55,
                wind_dir_day="E",
                wind_scale_day="1-2",
            )
        ]


@dataclass
class FakeChatModel:
    async def ainvoke(self, prompt: str) -> AIMessage:
        return AIMessage(
            content=(
                '{"summary":"Test plan","itinerary":[{"day":1,"title":"Classic Shanghai",'
                '"activities":["The Bund: riverside walk","Yu Garden: garden visit"]}],'
                '"tips":["Reserve popular restaurants."]}'
            )
        )


class FakeAmapClient:
    async def geocode(self, address: str, city: str | None = None) -> GeoPoint:
        if "Bund" in address:
            return GeoPoint(name=address, lon=121.490317, lat=31.240483)
        return GeoPoint(name=address, lon=121.492, lat=31.227)

    async def route(
        self,
        origin: GeoPoint,
        destination: GeoPoint,
        mode: str = "walking",
    ) -> RouteSummary:
        return RouteSummary(
            origin=origin,
            destination=destination,
            mode="walking",
            distance_meters=1800,
            duration_seconds=1500,
        )


def test_create_travel_plan_with_mocked_providers(monkeypatch) -> None:
    from app.agents import travel_graph

    monkeypatch.setattr(
        travel_graph,
        "create_chat_model",
        lambda user_settings=None: FakeChatModel(),
    )
    monkeypatch.setattr(travel_graph, "AmapClient", lambda user_settings=None: FakeAmapClient())
    monkeypatch.setattr(travel_graph, "WeatherClient", lambda user_settings=None: FakeWeatherClient())

    response = TestClient(app).post(
        "/api/travel/plan",
        json={
            "destination": "Shanghai",
            "travelers": 2,
            "interests": ["food", "history"],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["itinerary"][0]["title"] == "Classic Shanghai"
    
    activities = body["itinerary"][0]["activities"]
    assert len(activities) == 2
    
    assert activities[0]["location"] == "The Bund"
    assert activities[0]["description"] == "riverside walk"
    assert activities[0]["lat"] == 31.240483
    assert activities[0]["lon"] == 121.490317
    assert activities[0]["route_to_next"] is not None
    assert activities[0]["route_to_next"]["mode"] == "walking"
    assert activities[0]["route_to_next"]["distance_meters"] == 1800
    assert activities[0]["route_to_next"]["duration_minutes"] == 25
    
    assert activities[1]["location"] == "Yu Garden"
    assert activities[1]["description"] == "garden visit"
    assert activities[1]["lat"] == 31.227
    assert activities[1]["lon"] == 121.492
    assert activities[1]["route_to_next"] is None

    assert body["tips"][0] == "Reserve popular restaurants."
    assert body["weather"][0]["condition"] == "Sunny"
    assert body["weather"][0]["min_temp"] == 22
    assert body["weather"][0]["max_temp"] == 31
