import { TravelPlanResponse } from "../api/travel";

type ItineraryResultProps = {
  language: "en" | "zh-CN";
  plan: TravelPlanResponse | null;
};

const copy = {
  en: {
    preview: "Plan preview",
    previewHint: "Submit the trip details to generate an initial itinerary draft.",
    day: "Day",
    tips: "Tips",
    assumptions: "Assumptions",
  },
  "zh-CN": {
    preview: "计划预览",
    previewHint: "提交旅行信息后，这里会生成初版行程。",
    day: "第",
    tips: "提示",
    assumptions: "假设",
  },
};

export function ItineraryResult({ language, plan }: ItineraryResultProps) {
  const t = copy[language];

  if (!plan) {
    return (
      <div className="empty-state">
        <h2>{t.preview}</h2>
        <p>{t.previewHint}</p>
      </div>
    );
  }

  return (
    <div className="itinerary">
      <h2>{plan.summary}</h2>

      <div className="day-list">
        {plan.itinerary.map((day) => (
          <article className="day-card" key={day.day}>
            <p className="day-label">
              {language === "zh-CN" ? `${t.day} ${day.day} 天` : `${t.day} ${day.day}`}
            </p>
            <h3>{day.title}</h3>
            <ul>
              {day.activities.map((activity) => (
                <li key={activity}>{activity}</li>
              ))}
            </ul>
          </article>
        ))}
      </div>

      <div className="supporting-notes">
        <div>
          <h3>{t.tips}</h3>
          <ul>
            {plan.tips.map((tip) => (
              <li key={tip}>{tip}</li>
            ))}
          </ul>
        </div>

        {plan.assumptions.length > 0 ? (
          <div>
            <h3>{t.assumptions}</h3>
            <ul>
              {plan.assumptions.map((assumption) => (
                <li key={assumption}>{assumption}</li>
              ))}
            </ul>
          </div>
        ) : null}
      </div>
    </div>
  );
}
