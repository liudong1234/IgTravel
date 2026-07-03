# Transportation Mode Selection Plan

This plan outlines the implementation of multi-modal transportation selection for different stages of the travel itinerary.

## 1. Schema Enhancements
- **Request Level:** Add `preferred_transport` (e.g., `auto`, `walking`, `driving`, `transit`) to `TravelPlanRequest`.
- **Response Level:** Update `DayPlan` or a new `Activity` schema to include the transport mode used to reach the next destination.

## 2. Amap Client Updates
- **Expand Modes:** Update `AmapClient.route` to support:
    - `walking`
    - `driving`
    - `transit` (Amap Integration/Direction API)
    - `bicycling`
- **Error Handling:** Gracefully handle cases where a specific mode is unavailable (e.g., no transit between two points).

## 3. Intelligent Mode Selection Logic
In the `enrich_routes` node of the LangGraph:
- **Threshold-based:**
    - Distance < 1km: Default to `walking`.
    - Distance 1km - 5km: Prefer `transit` or `bicycling`.
    - Distance > 5km: Prefer `driving` or `transit`.
- **LLM Suggested:** Allow the LLM to suggest a mode in its activity description (e.g., "Take a taxi to..."), which the backend can parse and use for the Amap query.

## 4. Workflow Integration
- Update `enrich_routes` to call the appropriate Amap API based on the selected mode.
- Format the route notes to reflect the chosen mode (e.g., "Take Bus 101 for 20 mins").
