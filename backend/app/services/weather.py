import time
from dataclasses import dataclass
from datetime import date, timedelta

import httpx

from app.core.config import Settings, settings
from app.core.errors import AppConfigError, ExternalServiceError
from app.schemas.travel import UserApiSettings
from app.services.amap import GeoPoint


QWEATHER_BASE_URL = ''
QWEATHER_GEO_BASE_URL = ''

CITY_CACHE_TTL_SECONDS = 30 * 24 * 60 * 60
CURRENT_WEATHER_CACHE_TTL_SECONDS = 15 * 60
FORECAST_CACHE_TTL_SECONDS = 60 * 60

_city_cache: dict[str, tuple[float, "CityInfo"]] = {}
_current_weather_cache: dict[str, tuple[float, "CurrentWeather"]] = {}
_forecast_cache: dict[str, tuple[float, list["DailyForecast"]]] = {}


@dataclass(frozen=True)
class CityInfo:
    id: str
    name: str
    adm1: str
    adm2: str
    country: str
    lon: float
    lat: float
    timezone: str | None = None


@dataclass(frozen=True)
class CurrentWeather:
    location: str
    temperature: float
    feels_like: float
    weather: str
    icon: str
    wind_dir: str
    wind_scale: str
    humidity: int
    precip: float
    pressure: int
    visibility: int
    obs_time: str


@dataclass(frozen=True)
class DailyForecast:
    fx_date: str
    text_day: str
    text_night: str
    icon_day: str
    temp_max: int
    temp_min: int
    precip: float
    humidity: int
    wind_dir_day: str
    wind_scale_day: str
    sunrise: str | None = None
    sunset: str | None = None


def _cache_get[T](cache: dict[str, tuple[float, T]], key: str, ttl_seconds: float) -> T | None:
    entry = cache.get(key)
    if entry is None:
        return None
    expires_at, value = entry
    if time.monotonic() >= expires_at:
        cache.pop(key, None)
        return None
    return value


def _cache_set[T](cache: dict[str, tuple[float, T]], key: str, value: T, ttl_seconds: float) -> None:
    cache[key] = (time.monotonic() + ttl_seconds, value)


def trip_day_count(start_date: str | None, end_date: str | None, *, default: int = 3) -> int:
    if start_date and end_date:
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
        return max(1, (end - start).days + 1)
    return default


def filter_forecast_by_dates(
    forecast: list[DailyForecast],
    start_date: str | None,
    end_date: str | None,
) -> list[DailyForecast]:
    if not forecast or not start_date:
        return forecast

    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date) if end_date else start + timedelta(days=len(forecast) - 1)
    return [day for day in forecast if start <= date.fromisoformat(day.fx_date) <= end]


def forecast_for_itinerary_day(
    day_number: int,
    forecast: list[DailyForecast],
    start_date: str | None,
) -> DailyForecast | None:
    if not forecast:
        return None

    if start_date:
        target = (date.fromisoformat(start_date) + timedelta(days=day_number - 1)).isoformat()
        for day in forecast:
            if day.fx_date == target:
                return day
        return None

    if 1 <= day_number <= len(forecast):
        return forecast[day_number - 1]
    return None


_RAIN_KEYWORDS = (
    "rain",
    "drizzle",
    "shower",
    "storm",
    "thunder",
    "雨",
    "雷",
    "雪",
    "snow",
    "sleet",
    "hail",
    "霰",
)

_HEAVY_PRECIP_KEYWORDS = (
    "heavy",
    "storm",
    "torrential",
    "暴雨",
    "大雨",
    "暴雪",
    "大雪",
)


def is_rainy_condition(text: str) -> bool:
    lowered = text.lower()
    return any(keyword in lowered for keyword in _RAIN_KEYWORDS)


def is_heavy_precip_condition(text: str) -> bool:
    lowered = text.lower()
    return any(keyword in lowered for keyword in _HEAVY_PRECIP_KEYWORDS)


def should_prefer_sheltered_transport(
    day_forecast: DailyForecast | None,
    current_weather: CurrentWeather | None = None,
) -> bool:
    if day_forecast is not None:
        combined = f"{day_forecast.text_day} {day_forecast.text_night}"
        if is_heavy_precip_condition(combined) or is_rainy_condition(combined):
            return True
        if day_forecast.temp_max >= 32 or day_forecast.temp_min <= 5:
            return True

    if current_weather is not None:
        if is_rainy_condition(current_weather.weather):
            return True
        if current_weather.temperature >= 32 or current_weather.temperature <= 5:
            return True

    return False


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
        self._api_host = (
            user_settings.qweather_api_host
            if user_settings and user_settings.qweather_api_host
            else None
        )

        self._api_key = self._api_key or config.qweather_api_key
        self._api_host = self._api_host or config.qweather_api_host

        global QWEATHER_BASE_URL
        global QWEATHER_GEO_BASE_URL

        QWEATHER_BASE_URL = f'https://{self._api_host}/v7'
        QWEATHER_GEO_BASE_URL = f'https://{self._api_host}/geo/v2'
        self._timeout_seconds = timeout_seconds
        self._http_client = http_client

    def _require_api_key(self) -> str:
        if not self._api_key:
            raise AppConfigError(
                "QWEATHER_API_KEY is required to use QWeather."
            )
        return self._api_key

    def _require_api_host(self) -> str:
        if not self._api_key:
            raise AppConfigError(
                "QWEATHER_API_HOST is required to use QWeather."
            )
        return self._api_host

    async def lookup_city(
        self,
        city: str,
    ) -> CityInfo:
        cache_key = city.strip().lower()
        cached = _cache_get(_city_cache, cache_key, CITY_CACHE_TTL_SECONDS)
        if cached is not None:
            return cached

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

        city_info = CityInfo(
            id=first["id"],
            name=first["name"],
            adm1=first["adm1"],
            adm2=first["adm2"],
            country=first["country"],
            lon=float(first["lon"]),
            lat=float(first["lat"]),
            timezone=first.get("tz"),
        )
        _cache_set(_city_cache, cache_key, city_info, CITY_CACHE_TTL_SECONDS)
        return city_info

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
        cached = _cache_get(_current_weather_cache, location, CURRENT_WEATHER_CACHE_TTL_SECONDS)
        if cached is not None:
            return cached

        params = {
            "location": location,
            "key": self._require_api_key(),
        }

        data = await self._get_json(
            "/weather/now",
            params,
            base_url=QWEATHER_BASE_URL
        )

        now = data["now"]

        current = CurrentWeather(
            location=location,
            temperature=float(now["temp"]),
            feels_like=float(now["feelsLike"]),
            weather=now["text"],
            icon=now.get("icon", ""),
            wind_dir=now["windDir"],
            wind_scale=now["windScale"],
            humidity=int(now["humidity"]),
            precip=float(now["precip"]),
            pressure=int(now["pressure"]),
            visibility=int(now["vis"]),
            obs_time=now["obsTime"],
        )
        _cache_set(_current_weather_cache, location, current, CURRENT_WEATHER_CACHE_TTL_SECONDS)
        return current

    async def daily_forecast(
        self,
        location_id: str,
        *,
        days: int = 3,
    ) -> list[DailyForecast]:
        forecast_days = 7 if days > 3 else 3
        cache_key = f"{location_id}:{forecast_days}"
        cached = _cache_get(_forecast_cache, cache_key, FORECAST_CACHE_TTL_SECONDS)
        if cached is not None:
            return cached

        params = {
            "location": location_id,
            "key": self._require_api_key(),
        }

        data = await self._get_json(
            f"/weather/{forecast_days}d",
            params,
            base_url=QWEATHER_BASE_URL
        )

        daily = data.get("daily") or []
        forecast = [
            DailyForecast(
                fx_date=item["fxDate"],
                text_day=item["textDay"],
                text_night=item["textNight"],
                icon_day=item.get("iconDay", ""),
                temp_max=int(float(item["tempMax"])),
                temp_min=int(float(item["tempMin"])),
                precip=float(item.get("precip", 0) or 0),
                humidity=int(item.get("humidity", 0) or 0),
                wind_dir_day=item.get("windDirDay", ""),
                wind_scale_day=item.get("windScaleDay", ""),
                sunrise=item.get("sunrise"),
                sunset=item.get("sunset"),
            )
            for item in daily
        ]
        _cache_set(_forecast_cache, cache_key, forecast, FORECAST_CACHE_TTL_SECONDS)
        return forecast

    async def _get_json(
        self,
        path: str,
        params: dict[str, str],
        *,
        base_url: str = QWEATHER_BASE_URL,
    ) -> dict:

        if base_url is None:
            base_url = QWEATHER_BASE_URL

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
