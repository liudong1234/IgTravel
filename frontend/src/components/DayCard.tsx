import { ActivityCard } from "./ActivityCard";
import { DayPlan } from "../types/travel";
import { Calendar } from "lucide-react";

type Props = {
    language: "en" | "zh-CN";
    day: DayPlan;
};

export function DayCard({ language, day }: Props) {
    return (
        <article className="day-card glass-panel">
            <header className="day-card-header">
                <div className="day-badge">
                    <Calendar size={14} />
                    <span>
                        {language === "zh-CN"
                            ? `第 ${day.day} 天`
                            : `Day ${day.day}`}
                    </span>
                </div>
                <h3>{day.title}</h3>
            </header>

            <div className="activity-timeline">
                <ul className="activity-list">
                    {day.activities.map((activity, index) => (
                        <ActivityCard
                            key={`${activity.location}-${index}`}
                            activity={activity}
                            isLast={index === day.activities.length - 1}
                        />
                    ))}
                </ul>
            </div>
        </article>
    );
}