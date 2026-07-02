from dataclasses import dataclass

import httpx

from app.core.config import Settings, settings
from app.core.errors import AppConfigError, ExternalServiceError
from app.schemas.travel import UserApiSettings
from app.services.amap import GeoPoint


QWEATHER_BASE_URL = "https://devapi.qweather.com/v7"
QWEATHER_GEO_BASE_URL = "https://geoapi.qweather.com/v2"


@dataclass(frozen=True)
class CityInfo:
    id: str
    name: str
    adm1: str
    adm2: str
    country: str
    lon: float
    lat: float


@dataclass(frozen=True)
class CurrentWeather:
    location: str
    temperature: float
    feels_like: float
    weather: str
    wind_dir: str
    wind_scale: str
    humidity: int
    precip: float
    pressure: int
    visibility: int
    obs_time: str


class WeatherClient:

    def __init__(
        self,
        config: Settings = settings,
        *,
        user_settings: UserApiSettings | None = None,
        timeout_seconds: float = 8.0,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._api_key = (
            user_settings.qweather_api_key
            if user_settings and user_settings.qweather_api_key
            else None
        )
        self._api_key = self._api_key or config.qweather_api_key

        self._timeout_seconds = timeout_seconds
        self._http_client = http_client

    def _require_api_key(self) -> str:
        if not self._api_key:
            raise AppConfigError(
                "QWEATHER_API_KEY is required to use QWeather."
            )
        return self._api_key

    # ------------------------------------------------------------------
    # Geo API
    # ------------------------------------------------------------------

    async def lookup_city(
        self,
        city: str,
    ) -> CityInfo:

        params = {
            "location": city,
            "key": self._require_api_key(),
        }

        data = await self._get_json(
            "/city/lookup",
            params,
            base_url=QWEATHER_GEO_BASE_URL,
        )

        locations = data.get("location") or []

        if not locations:
            raise ExternalServiceError(
                f"QWeather lookup returned no result for '{city}'."
            )

        first = locations[0]

        return CityInfo(
            id=first["id"],
            name=first["name"],
            adm1=first["adm1"],
            adm2=first["adm2"],
            country=first["country"],
            lon=float(first["lon"]),
            lat=float(first["lat"]),
        )

    # ------------------------------------------------------------------
    # Weather API
    # ------------------------------------------------------------------

    async def current_weather(
        self,
        point: GeoPoint,
    ) -> CurrentWeather:
        return await self.current_weather_by_location(
            point.lon,
            point.lat,
        )

    async def current_weather_by_location(
        self,
        lon: float,
        lat: float,
    ) -> CurrentWeather:
        return await self._current_weather(
            f"{lon:.6f},{lat:.6f}"
        )

    async def current_weather_by_location_id(
        self,
        location_id: str,
    ) -> CurrentWeather:
        return await self._current_weather(location_id)

    async def _current_weather(
        self,
        location: str,
    ) -> CurrentWeather:

        params = {
            "location": location,
            "key": self._require_api_key(),
        }

        data = await self._get_json(
            "/weather/now",
            params,
        )

        now = data["now"]

        return CurrentWeather(
            location=location,
            temperature=float(now["temp"]),
            feels_like=float(now["feelsLike"]),
            weather=now["text"],
            wind_dir=now["windDir"],
            wind_scale=now["windScale"],
            humidity=int(now["humidity"]),
            precip=float(now["precip"]),
            pressure=int(now["pressure"]),
            visibility=int(now["vis"]),
            obs_time=now["obsTime"],
        )

    # ------------------------------------------------------------------
    # HTTP
    # ------------------------------------------------------------------

    async def _get_json(
        self,
        path: str,
        params: dict[str, str],
        *,
        base_url: str = QWEATHER_BASE_URL,
    ) -> dict:

        if self._http_client is not None:
            response = await self._http_client.get(
                f"{base_url}{path}",
                params=params,
            )
            return self._parse_response(response)

        async with httpx.AsyncClient(
            timeout=self._timeout_seconds,
        ) as client:

            response = await client.get(
                f"{base_url}{path}",
                params=params,
            )

            return self._parse_response(response)

    @staticmethod
    def _parse_response(
        response: httpx.Response,
    ) -> dict:

        try:
            response.raise_for_status()
            data = response.json()

        except httpx.HTTPError as exc:
            raise ExternalServiceError(
                f"QWeather request failed: {exc}"
            ) from exc

        except ValueError as exc:
            raise ExternalServiceError(
                "QWeather returned non-JSON data."
            ) from exc

        if data.get("code") != "200":
            raise ExternalServiceError(
                f"QWeather request failed: {data.get('code')}"
            )

        return data