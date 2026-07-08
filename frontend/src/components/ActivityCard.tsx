import { RouteCard } from "./RouteCard";
import { Activity } from "../types/travel";
import { MapPin, Info } from "lucide-react";

type Props = {
    activity: Activity;
    isLast?: boolean;
};

export function ActivityCard({ activity, isLast }: Props) {
    return (
        <li className={`activity-item ${isLast ? "last-item" : ""}`}>
            <div className="activity-visual">
                <div className="activity-dot"></div>
                {!isLast && <div className="activity-line"></div>}
            </div>

            <div className="activity-content">
                <div className="activity-location">
                    <MapPin size={16} className="loc-icon" />
                    <strong>{activity.location}</strong>
                </div>

                <div className="activity-description">
                    <Info size={14} className="desc-icon" />
                    <p>{activity.description}</p>
                </div>

                {activity.route_to_next && (
                    <RouteCard route={activity.route_to_next} />
                )}
            </div>
        </li>
    );
}