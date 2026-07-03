import { WeatherSummary } from "../types/travel";
import { getWeatherEmoji } from "../utils/weather";

type WeatherSummaryProps = {
  language: "en" | "zh-CN";
  weather: WeatherSummary[];
};

export function WeatherSummaryBar({ language, weather }: WeatherSummaryProps) {
  if (!weather.length) {
    return null;
  }

  return (
    <section className="weather-summary" aria-label={language === "zh-CN" ? "天气预报" : "Weather forecast"}>
      <h3>{language === "zh-CN" ? "行期天气" : "Trip Weather"}</h3>
      <div className="weather-list">
        {weather.map((day) => (
          <div className="weather-item" key={day.date}>
            <span className="weather-icon" aria-hidden="true">
              {getWeatherEmoji(day.icon)}
            </span>
            <div className="weather-details">
              <span className="weather-date">{day.date}</span>
              <span className="weather-condition">{day.condition}</span>
            </div>
            <span className="weather-temp">
              {day.min_temp}~{day.max_temp}°C
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}
