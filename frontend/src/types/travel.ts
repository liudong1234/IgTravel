export type TravelPlanRequest = {
  destination: string;
  departure_city?: string;
  start_date?: string;
  end_date?: string;
  travelers: number;
  budget?: string;
  interests: string[];
  notes?: string;
  response_language: string;
  user_settings?: UserApiSettings;
};

export type UserApiSettings = {
  ai_provider?: string;
  ai_api_key?: string;
  ai_base_url?: string;
  ai_model?: string;
  amap_api_key?: string;
  qweather_api_key?: string;
};

export type WeatherSummary = {
  date: string;
  condition: string;
  icon: string;
  min_temp: number;
  max_temp: number;
  precip?: number;
  humidity?: number;
};

export type RouteInfo = {
  mode: string;
  distance_meters: number;
  duration_minutes: number;
  polyline?: string | null;
};

export type Activity = {
  location: string;
  description: string;
  lat?: number;
  lon?: number;
  route_to_next?: RouteInfo | null;
};

export type DayPlan = {
  day: number;
  title: string;
  activities: Activity[];
};

export type TravelPlanResponse = {
  summary: string;
  itinerary: DayPlan[];
  tips: string[];
  assumptions: string[];
  weather: WeatherSummary[];
};

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export async function createTravelPlan(payload: TravelPlanRequest): Promise<TravelPlanResponse> {
  const response = await fetch(`${API_BASE_URL}/api/travel/plan`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(`Failed to create travel plan: ${response.status}`);
  }

  return response.json();
}
