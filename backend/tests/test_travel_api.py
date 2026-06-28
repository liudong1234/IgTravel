from dataclasses import dataclass

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from app.main import app
from app.services.amap import GeoPoint, RouteSummary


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
    assert "Route reference: The Bund -> Yu Garden" in body["itinerary"][0]["activities"][-1]
    assert body["tips"][0] == "Reserve popular restaurants."
