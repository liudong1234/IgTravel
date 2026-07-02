export function getModeIcon(mode: string) {
  switch (mode.toLowerCase()) {
    case "walking":
      return "🚶";

    case "driving":
      return "🚗";

    case "transit":
      return "🚇";

    case "cycling":
      return "🚴";

    default:
      return "➡️";
  }
}