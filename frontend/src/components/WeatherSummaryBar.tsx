import { WeatherSummary } from "../types/travel";
import { getWeatherEmoji, formatWeatherDate } from "../utils/weather";
import { CloudRain, Droplets } from "lucide-react";

type WeatherSummaryProps = {
  language: "en" | "zh-CN";
  weather: WeatherSummary[];
};

export function WeatherSummaryBar({ language, weather }: WeatherSummaryProps) {
  if (!weather.length) {
    return null;
  }

  return (
    <section className="weather-summary glass-panel" aria-label={language === "zh-CN" ? "天气预报" : "Weather forecast"}>
      <header className="weather-header">
        <h3>{language === "zh-CN" ? "全程天气概览" : "Trip Weather Overview"}</h3>
      </header>
      <div className="weather-scroll-container">
        <div className="weather-list">
          {weather.map((day) => (
            <div className="weather-item" key={day.date}>
              <div className="weather-day-header">
                 <span className="weather-date">{formatWeatherDate(day.date, language)}</span>
              </div>
              
              <div className="weather-main">
                <span className="weather-icon" title={day.condition}>
                  {getWeatherEmoji(day.icon)}
                </span>
                <div className="weather-temp-range">
                  <span className="max-temp">{day.max_temp}°</span>
                  <span className="min-temp">{day.min_temp}°</span>
                </div>
              </div>

              <div className="weather-stats">
                <div className="weather-stat" title={language === "zh-CN" ? "降水量" : "Precipitation"}>
                  <CloudRain size={12} />
                  <span>{day.precip ?? 0}mm</span>
                </div>
                <div className="weather-stat" title={language === "zh-CN" ? "湿度" : "Humidity"}>
                  <Droplets size={12} />
                  <span>{day.humidity ?? 0}%</span>
                </div>
              </div>
              
              <span className="weather-desc">{day.condition}</span>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
