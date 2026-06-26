from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.schemas.travel import DayPlan, TravelPlanRequest, TravelPlanResponse


class TravelPlannerState(TypedDict):
    request: TravelPlanRequest
    assumptions: list[str]
    itinerary: list[DayPlan]
    tips: list[str]


def collect_requirements(state: TravelPlannerState) -> TravelPlannerState:
    request = state["request"]
    assumptions: list[str] = []

    if request.start_date is None or request.end_date is None:
        assumptions.append("Dates were not fully specified, so the draft uses a flexible 3-day plan.")
    if request.budget is None:
        assumptions.append("Budget was not specified, so the draft assumes a mid-range trip.")
    if not request.interests:
        assumptions.append("Interests were not specified, so the draft balances food, landmarks, and rest.")

    return {**state, "assumptions": assumptions}


def draft_itinerary(state: TravelPlannerState) -> TravelPlannerState:
    request = state["request"]
    interests = ", ".join(request.interests) if request.interests else "classic highlights"

    itinerary = [
        DayPlan(
            day=1,
            title=f"Arrival and first look at {request.destination}",
            activities=[
                "Arrive, check in, and recover from transit.",
                f"Take an easy walk through a central area known for {interests}.",
                "Choose a relaxed dinner close to the hotel.",
            ],
        ),
        DayPlan(
            day=2,
            title="Core sightseeing day",
            activities=[
                "Visit the primary landmark or historic district in the morning.",
                "Reserve the afternoon for one focused interest-based experience.",
                "Add a local food stop and a low-effort evening route.",
            ],
        ),
        DayPlan(
            day=3,
            title="Local texture and departure buffer",
            activities=[
                "Explore a neighborhood market, park, or museum.",
                "Leave a flexible block for shopping, weather changes, or rest.",
                "Depart with enough buffer for airport or train transfer.",
            ],
        ),
    ]

    return {**state, "itinerary": itinerary}


def add_travel_tips(state: TravelPlannerState) -> TravelPlannerState:
    request = state["request"]
    tips = [
        "Book refundable accommodation until flights or trains are confirmed.",
        "Group nearby sights on the same day to reduce transit time.",
        f"Validate opening hours and reservation rules for {request.destination} before final booking.",
    ]
    return {**state, "tips": tips}


def build_graph():
    graph = StateGraph(TravelPlannerState)
    graph.add_node("collect_requirements", collect_requirements)
    graph.add_node("draft_itinerary", draft_itinerary)
    graph.add_node("add_travel_tips", add_travel_tips)

    graph.set_entry_point("collect_requirements")
    graph.add_edge("collect_requirements", "draft_itinerary")
    graph.add_edge("draft_itinerary", "add_travel_tips")
    graph.add_edge("add_travel_tips", END)
    return graph.compile()


travel_planner_graph = build_graph()


async def run_travel_planner(request: TravelPlanRequest) -> TravelPlanResponse:
    initial_state: TravelPlannerState = {
        "request": request,
        "assumptions": [],
        "itinerary": [],
        "tips": [],
    }
    result = await travel_planner_graph.ainvoke(initial_state)

    return TravelPlanResponse(
        summary=f"Draft travel plan for {request.travelers} traveler(s) visiting {request.destination}.",
        itinerary=result["itinerary"],
        tips=result["tips"],
        assumptions=result["assumptions"],
    )

