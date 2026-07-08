from dataclasses import dataclass
from typing import Literal

import httpx

from app.core.config import Settings, settings
from app.core.errors import AppConfigError, ExternalServiceError
from app.schemas.travel import UserApiSettings


AMAP_BASE_URL = "https://restapi.amap.com/v3"
RouteMode = Literal["walking", "driving", "bicycling", "transit"]


@dataclass(frozen=True)
class GeoPoint:
    name: str
    lon: float
    lat: float
    formatted_address: str | None = None

    @property
    def amap_location(self) -> str:
        return f"{self.lon:.6f},{self.lat:.6f}"


@dataclass(frozen=True)
class RouteSummary:
    origin: GeoPoint
    destination: GeoPoint
    mode: RouteMode
    distance_meters: int
    duration_seconds: int
    polyline: str | None = None

    @property
    def duration_minutes(self) -> int:
        return max(1, round(self.duration_seconds / 60))


class AmapClient:
    def __init__(
        self,
        config: Settings = settings,
        *,
        user_settings: UserApiSettings | None = None,
        timeout_seconds: float = 8.0,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._api_key = user_settings.amap_api_key if user_settings and user_settings.amap_api_key else None
        self._api_key = self._api_key or config.amap_api_key
        self._timeout_seconds = timeout_seconds
        self._http_client = http_client

    def _require_api_key(self) -> str:
        if not self._api_key:
            raise AppConfigError("AMAP_API_KEY is required to use Amap geocoding and routing.")
        return self._api_key

    async def geocode(self, address: str, city: str | None = None) -> GeoPoint:
        params = {
            "key": self._require_api_key(),
            "address": address,
            "output": "JSON",
        }
        if city:
            params["city"] = city

        data = await self._get_json("/geocode/geo", params)
        geocodes = data.get("geocodes") or []
        if not geocodes:
            raise ExternalServiceError(f"Amap geocode returned no result for '{address}'.")

        first = geocodes[0]
        location = first.get("location")
        if not isinstance(location, str) or "," not in location:
            raise ExternalServiceError(f"Amap geocode returned an invalid location for '{address}'.")

        lon_text, lat_text = location.split(",", maxsplit=1)
        return GeoPoint(
            name=address,
            lon=float(lon_text),
            lat=float(lat_text),
            formatted_address=first.get("formatted_address"),
        )

    async def route(
        self,
        origin: GeoPoint,
        destination: GeoPoint,
        mode: RouteMode = "walking",
        city: str | None = None,
    ) -> RouteSummary:
        if mode not in ("walking", "driving", "bicycling", "transit"):
            raise ValueError("mode must be 'walking', 'driving', 'bicycling', or 'transit'.")

        params = {
            "key": self._require_api_key(),
            "origin": origin.amap_location,
            "destination": destination.amap_location,
            "output": "JSON",
        }

        if mode == "transit":
            if not city:
                raise ValueError("city parameter is required for transit routing.")
            params["city"] = city
            path = "/direction/transit/integrated"
        else:
            path = f"/direction/{mode}"

        data = await self._get_json(path, params)
        
        if mode == "transit":
            transits = data.get("transits") or []
            if not transits:
                raise ExternalServiceError(
                    f"Amap transit route returned no path from '{origin.name}' to '{destination.name}'."
                )
            first = transits[0]
            # Transit response differs; often distance is not at top level or is in a different field.
            # Based on Amap API, 'duration' is usually available.
            # We use 0 for distance if not easily found in the top level of transit summary, 
            # but often the first segment's distance or total is available.
            distance = first.get("distance", 0)
            duration = first.get("duration", 0)
            # Transit polyline is usually in the first segment or a specific field.
            polyline = None # Transit polylines are complex (multi-modal), simplifying to None for now.
        else:
            paths = (data.get("route") or {}).get("paths") or []
            if not paths:
                raise ExternalServiceError(
                    f"Amap {mode} route returned no path from '{origin.name}' to '{destination.name}'."
                )
            first = paths[0]
            distance = first.get("distance", 0)
            duration = first.get("duration", 0)
            
            # Extract and join step polylines if present
            polyline_parts = []
            for step in first.get("steps") or []:
                step_polyline = step.get("polyline")
                if step_polyline:
                    polyline_parts.append(step_polyline)
            polyline = ";".join(polyline_parts) if polyline_parts else None

        return RouteSummary(
            origin=origin,
            destination=destination,
            mode=mode,
            distance_meters=int(float(distance)),
            duration_seconds=int(float(duration)),
            polyline=polyline,
        )

    async def get_adaptive_route(
        self,
        origin: GeoPoint,
        destination: GeoPoint,
        city: str | None = None,
    ) -> RouteSummary:
        # First, get a baseline driving route to determine distance
        baseline = await self.route(origin, destination, mode="driving")
        dist = baseline.distance_meters

        # Adaptive selection logic
        if dist < 1500:
            selected_mode: RouteMode = "walking"
        elif dist < 5000:
            selected_mode = "bicycling" if not city else "transit"
        else:
            selected_mode = "transit" if city else "driving"

        # Return the actual route for the selected mode
        try:
            return await self.route(origin, destination, mode=selected_mode, city=city)
        except ExternalServiceError:
            # Fallback to the baseline driving route if the selected mode fails
            return baseline

    async def search_places(self, keyword: str, city: str | None = None) -> list[dict[str, str]]:
        params = {
            "key": self._require_api_key(),
            "keywords": keyword,
            "output": "JSON",
        }
        if city:
            params["city"] = city

        data = await self._get_json("/place/text", params)
        pois = data.get("pois") or []
        
        return [
            {"name": poi.get("name", ""), "address": poi.get("formatted_address", "")}
            for poi in pois
        ]

    async def search_districts(self, keywords: str) -> list[dict[str, str]]:
        params = {
            "key": self._require_api_key(),
            "keywords": keywords,
            "subdistrict": "3",   # 获取完整行政区树
            "output": "JSON",
        }

        data = await self._get_json("/config/district", params)

        result: list[dict[str, str]] = []

        def walk(node: dict, parents: list[str]):
            name = node.get("name", "")
            level = node.get("level", "")

            path = parents + [name]

            # 仅返回区/县级
            if level == "district":
                result.append(
                    {
                        "name": name,
                        "address": " / ".join(path),
                        "level": level,
                        "adcode": node.get("adcode", ""),
                        "center": node.get("center", ""),
                    }
                )

            for child in node.get("districts", []):
                if isinstance(child, dict):
                    walk(child, path)

        for root in data.get("districts", []):
            if isinstance(root, dict):
                walk(root, [])

        # 去重（有些关键词会返回重复行政区）
        seen = set()
        unique = []
        for item in result:
            key = item["adcode"] or item["address"]
            if key not in seen:
                seen.add(key)
                unique.append(item)

        return unique

    async def _get_json(self, path: str, params: dict[str, str]) -> dict:
        if self._http_client is not None:
            response = await self._http_client.get(f"{AMAP_BASE_URL}{path}", params=params)
            return self._parse_response(response)

        async with httpx.AsyncClient(timeout=self._timeout_seconds) as client:
            response = await client.get(f"{AMAP_BASE_URL}{path}", params=params)
            return self._parse_response(response)

    @staticmethod
    def _parse_response(response: httpx.Response) -> dict:
        try:
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPError as exc:
            raise ExternalServiceError(f"Amap request failed: {exc}") from exc
        except ValueError as exc:
            raise ExternalServiceError("Amap returned non-JSON data.") from exc

        if data.get("status") != "1":
            info = data.get("info") or "unknown error"
            raise ExternalServiceError(f"Amap request failed: {info}.")
        return data
