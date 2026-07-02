import { ActivityCard } from "./ActivityCard";
import { DayPlan } from "../types/travel";

type Props = {
    language: "en" | "zh-CN";
    day: DayPlan;
};

export function DayCard({ language, day }: Props) {
    return (
        <article className="day-card">
            <p className="day-label">
                {language === "zh-CN"
                    ? `第 ${day.day} 天`
                    : `Day ${day.day}`}
            </p>

            <h3>{day.title}</h3>

            <ul className="activity-list">
                {day.activities.map((activity, index) => (
                    <ActivityCard
                        key={`${activity.location}-${index}`}
                        activity={activity}
                    />
                ))}
            </ul>
        </article>
    );
}