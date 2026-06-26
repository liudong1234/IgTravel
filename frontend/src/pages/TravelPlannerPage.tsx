import { FormEvent, useState } from "react";
import { CalendarDays, MapPin, Send, Users } from "lucide-react";

import { createTravelPlan, TravelPlanResponse } from "../api/travel";
import { ItineraryResult } from "../components/ItineraryResult";

const interestOptions = ["food", "history", "nature", "shopping", "family", "nightlife"];

export function TravelPlannerPage() {
  const [destination, setDestination] = useState("Tokyo");
  const [departureCity, setDepartureCity] = useState("Shanghai");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [travelers, setTravelers] = useState(2);
  const [budget, setBudget] = useState("mid-range");
  const [interests, setInterests] = useState<string[]>(["food", "history"]);
  const [notes, setNotes] = useState("");
  const [plan, setPlan] = useState<TravelPlanResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsLoading(true);
    setError(null);

    try {
      const nextPlan = await createTravelPlan({
        destination,
        departure_city: departureCity || undefined,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        travelers,
        budget: budget || undefined,
        interests,
        notes: notes || undefined,
      });
      setPlan(nextPlan);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Failed to create travel plan.");
    } finally {
      setIsLoading(false);
    }
  }

  function toggleInterest(interest: string) {
    setInterests((current) =>
      current.includes(interest)
        ? current.filter((item) => item !== interest)
        : [...current, interest],
    );
  }

  return (
    <main className="app-shell">
      <section className="planner">
        <div className="planner-header">
          <div>
            <p className="eyebrow">IgTraval</p>
            <h1>AI travel planner</h1>
          </div>
        </div>

        <form className="planner-form" onSubmit={handleSubmit}>
          <label>
            <span>
              <MapPin size={16} /> Destination
            </span>
            <input value={destination} onChange={(event) => setDestination(event.target.value)} />
          </label>

          <label>
            <span>
              <MapPin size={16} /> Departure city
            </span>
            <input
              value={departureCity}
              onChange={(event) => setDepartureCity(event.target.value)}
            />
          </label>

          <div className="form-grid">
            <label>
              <span>
                <CalendarDays size={16} /> Start
              </span>
              <input
                type="date"
                value={startDate}
                onChange={(event) => setStartDate(event.target.value)}
              />
            </label>
            <label>
              <span>
                <CalendarDays size={16} /> End
              </span>
              <input type="date" value={endDate} onChange={(event) => setEndDate(event.target.value)} />
            </label>
          </div>

          <div className="form-grid">
            <label>
              <span>
                <Users size={16} /> Travelers
              </span>
              <input
                type="number"
                min="1"
                max="20"
                value={travelers}
                onChange={(event) => setTravelers(Number(event.target.value))}
              />
            </label>
            <label>
              <span>Budget</span>
              <select value={budget} onChange={(event) => setBudget(event.target.value)}>
                <option value="budget">Budget</option>
                <option value="mid-range">Mid-range</option>
                <option value="premium">Premium</option>
              </select>
            </label>
          </div>

          <fieldset>
            <legend>Interests</legend>
            <div className="chips">
              {interestOptions.map((interest) => (
                <button
                  type="button"
                  className={interests.includes(interest) ? "chip selected" : "chip"}
                  key={interest}
                  onClick={() => toggleInterest(interest)}
                >
                  {interest}
                </button>
              ))}
            </div>
          </fieldset>

          <label>
            <span>Notes</span>
            <textarea value={notes} onChange={(event) => setNotes(event.target.value)} rows={4} />
          </label>

          {error ? <p className="error">{error}</p> : null}

          <button className="submit-button" disabled={isLoading || !destination.trim()} type="submit">
            <Send size={16} />
            {isLoading ? "Planning..." : "Create plan"}
          </button>
        </form>
      </section>

      <section className="results">
        <ItineraryResult plan={plan} />
      </section>
    </main>
  );
}

