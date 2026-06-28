import httpx
import pytest

from app.core.config import Settings
from app.core.errors import ExternalServiceError
from app.services.amap import AmapClient, GeoPoint


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_geocode_parses_first_result() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v3/geocode/geo"
        return httpx.Response(
            200,
            json={
                "status": "1",
                "info": "OK",
                "geocodes": [
                    {
                        "formatted_address": "Shanghai Bund",
                        "location": "121.490317,31.240483",
                    }
                ],
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        client = AmapClient(Settings(amap_api_key="amap-key", _env_file=None), http_client=http_client)
        point = await client.geocode("Shanghai Bund", city="Shanghai")

    assert point.lon == 121.490317
    assert point.lat == 31.240483
    assert point.formatted_address == "Shanghai Bund"


@pytest.mark.anyio
async def test_route_parses_first_path() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v3/direction/walking"
        return httpx.Response(
            200,
            json={
                "status": "1",
                "info": "OK",
                "route": {"paths": [{"distance": "1500", "duration": "1200"}]},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        client = AmapClient(Settings(amap_api_key="amap-key", _env_file=None), http_client=http_client)
        route = await client.route(
            GeoPoint(name="A", lon=121.0, lat=31.0),
            GeoPoint(name="B", lon=121.1, lat=31.1),
        )

    assert route.distance_meters == 1500
    assert route.duration_seconds == 1200
    assert route.duration_minutes == 20


@pytest.mark.anyio
async def test_amap_status_zero_raises_external_service_error() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"status": "0", "info": "INVALID_USER_KEY"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        client = AmapClient(Settings(amap_api_key="bad-key", _env_file=None), http_client=http_client)
        with pytest.raises(ExternalServiceError, match="INVALID_USER_KEY"):
            await client.geocode("Shanghai")
