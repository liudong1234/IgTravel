import { TravelPlanResponse } from "../api/travel";

type ItineraryResultProps = {
  plan: TravelPlanResponse | null;
};

export function ItineraryResult({ plan }: ItineraryResultProps) {
  if (!plan) {
    return (
      <div className="empty-state">
        <h2>Plan preview</h2>
        <p>Submit the trip details to generate an initial itinerary draft.</p>
      </div>
    );
  }

  return (
    <div className="itinerary">
      <h2>{plan.summary}</h2>

      <div className="day-list">
        {plan.itinerary.map((day) => (
          <article className="day-card" key={day.day}>
            <p className="day-label">Day {day.day}</p>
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
          <h3>Tips</h3>
          <ul>
            {plan.tips.map((tip) => (
              <li key={tip}>{tip}</li>
            ))}
          </ul>
        </div>

        {plan.assumptions.length > 0 ? (
          <div>
            <h3>Assumptions</h3>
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

