const WEATHER_ICON_EMOJI: Record<string, string> = {
  "100": "☀️",
  "101": "⛅",
  "102": "⛅",
  "103": "⛅",
  "104": "☁️",
  "150": "🌙",
  "151": "🌙",
  "152": "🌙",
  "153": "🌙",
  "300": "🌦️",
  "301": "🌧️",
  "302": "⛈️",
  "303": "⛈️",
  "304": "⛈️",
  "305": "🌧️",
  "306": "🌧️",
  "307": "🌧️",
  "308": "🌧️",
  "309": "🌧️",
  "310": "🌧️",
  "311": "🌧️",
  "312": "🌧️",
  "313": "🌧️",
  "314": "🌧️",
  "315": "🌧️",
  "316": "🌧️",
  "317": "🌧️",
  "318": "🌧️",
  "399": "🌧️",
  "400": "🌨️",
  "401": "🌨️",
  "402": "❄️",
  "403": "❄️",
  "404": "🌨️",
  "405": "🌨️",
  "406": "🌨️",
  "407": "🌨️",
  "408": "❄️",
  "409": "❄️",
  "410": "❄️",
  "499": "❄️",
  "500": "🌫️",
  "501": "🌫️",
  "502": "🌫️",
  "503": "🌫️",
  "504": "🌫️",
  "507": "🌪️",
  "508": "🌪️",
  "509": "🌫️",
  "510": "🌫️",
  "511": "🌫️",
  "512": "🌫️",
  "513": "🌫️",
  "514": "🌫️",
  "515": "🌫️",
};

export function getWeatherEmoji(icon: string): string {
  return WEATHER_ICON_EMOJI[icon] ?? "🌡️";
}

export function formatWeatherDate(dateStr: string, language: string): string {
  try {
    const d = new Date(dateStr);
    if (isNaN(d.getTime())) return dateStr;
    
    return d.toLocaleDateString(language === "zh-CN" ? "zh-CN" : "en-US", {
      month: "short",
      day: "numeric",
      weekday: "short",
    });
  } catch {
    return dateStr;
  }
}
