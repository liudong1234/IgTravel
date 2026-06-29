# Detailed Route Information Plan

This plan outlines how to provide more granular distance and route data to the frontend.

## 1. Data Structure Refactoring
Currently, `activities` is a `list[str]`. We should move to a structured model.
- **New `Activity` Schema:**
    ```python
    class Activity(BaseModel):
        location: str
        description: str
        # Fields below are populated during enrichment
        lat: float | None = None
        lon: float | None = None
        route_to_next: RouteInfo | None = None

    class RouteInfo(BaseModel):
        mode: str
        distance_meters: int
        duration_minutes: int
        polyline: str | None = None # Optional: for drawing on a map
    ```

## 2. Enrichment Node Updates
- Update `enrich_routes` to populate these structured fields instead of appending strings to a list.
- Store the geocoded coordinates for each activity.
- Optionally fetch `polyline` data from Amap to allow the frontend to render the actual path on a map.

## 3. Frontend Compatibility
- This is a breaking change for the API.
- The `TravelPlanResponse` will now return a list of `Activity` objects per day.
- Update the frontend `ItineraryResult` component to handle the new structured data.

## 4. Benefit
- Allows the UI to show a map with pins for each activity.
- Enables "Get Directions" buttons that link to map apps.
- Provides a much more professional and interactive user experience.
