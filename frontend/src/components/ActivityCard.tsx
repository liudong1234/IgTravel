import { RouteCard } from "./RouteCard";
import { Activity } from "../types/travel";

type Props = {
    activity: Activity;
};

export function ActivityCard({ activity }: Props) {
    return (
        <li className="activity-item">
            <div className="activity-location">
                <strong>{activity.location}</strong>
            </div>

            <div className="activity-description">
                {activity.description}
            </div>

            {activity.route_to_next && (
                <RouteCard route={activity.route_to_next} />
            )}
        </li>
    );
}