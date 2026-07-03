import { TravelPlanResponse } from "../types/travel";
import { DayCard } from "./DayCard";
import { EmptyState } from "./EmptyState";
import { SupportingNotes } from "./SupportingNotes";
import { WeatherSummaryBar } from "./WeatherSummaryBar";

type ItineraryResultProps = {
  language: "en" | "zh-CN";
  plan: TravelPlanResponse | null;
};

export function ItineraryResult({ language, plan }: ItineraryResultProps) {

  if (!plan) {
      return <EmptyState language={language} />;
  }

  return (
    <div className="itinerary">
      <header className="itinerary-header">
        <span className="itinerary-eyebrow">
          {language === "zh-CN" ? "行旅漫游卷轴已绘就" : "BESPOKE JOURNEY CHRONICLE"}
        </span>
        <h2>{plan.summary}</h2>
        <div className="itinerary-deco-line"></div>
      </header>

      <WeatherSummaryBar language={language} weather={plan.weather ?? []} />

      <div className="day-list">
        {plan.itinerary.map(day => (
          <DayCard
            key={day.day}
            language={language}
            day={day}
          />
        ))}
      </div>

      <SupportingNotes
        language={language}
        tips={plan.tips}
        assumptions={plan.assumptions}
      />
    </div>
  );
}
