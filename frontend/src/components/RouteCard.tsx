import { RouteInfo } from "../types/travel";
import { getModeIcon } from "../utils/transport";


type Props = {
    route: RouteInfo;
};

export function RouteCard({ route }: Props) {
    return (
        <div className="route-card">
            <span>{getModeIcon(route.mode)}</span>

            <span>
                {route.mode} ·{" "}
                {(route.distance_meters / 1000).toFixed(1)} km ·{" "}
                {route.duration_minutes} min
            </span>
        </div>
    );
}