import { TravelPlanResponse } from "../api/travel";

type ItineraryResultProps = {
  language: "en" | "zh-CN";
  plan: TravelPlanResponse | null;
};

const copy = {
  en: {
    preview: "Chronicle Frame",
    previewHint: "Provide your travel parameters on the left to paint your bespoke chronicle.",
    day: "Day",
    tips: "Sojourner Tips",
    assumptions: "Base Assumptions",
  },
  "zh-CN": {
    preview: "行笺绘卷",
    previewHint: "在左侧面板中填入旅途设想，于此启笔勾勒您的专属行程。",
    day: "第",
    tips: "行旅锦囊",
    assumptions: "规划考量",
  },
};

export function ItineraryResult({ language, plan }: ItineraryResultProps) {
  const t = copy[language];

  if (!plan) {
    return (
      <div className="empty-state">
        <div className="empty-state-frame">
          <span className="empty-state-decoration">❋</span>
          <h2>{t.preview}</h2>
          <p className="empty-state-hint">{t.previewHint}</p>
          <div className="empty-state-divider"></div>
          <p className="empty-state-quote">
            {language === "zh-CN"
              ? "「步履所及，皆为胜景。愿以此笺，伴君探寻世间风雅。」"
              : '"To travel, to experience and learn: that is to live." — Lauren Bacall'}
          </p>
        </div>
      </div>
    );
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
