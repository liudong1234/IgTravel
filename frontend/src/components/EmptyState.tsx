

type Props = {
    language: "en" | "zh-CN";
};

const copy = {
  en: {
    preview: "Chronicle Frame",
    previewHint: "Provide your travel parameters on the left to paint your bespoke chronicle.",
    day: "Day",
    tips: "Sojourner Tips",
    assumptions: "Base Assumptions",
  },
  "zh-CN": {
    preview: "行笺绘卷",
    previewHint: "在左侧面板中填入旅途设想，于此启笔勾勒您的专属行程。",
    day: "第",
    tips: "行旅锦囊",
    assumptions: "规划考量",
  },
};

export function EmptyState({ language }: Props) {
    const t = copy[language];

    return (
      <div className="empty-state">
        <div className="empty-state-frame">
          <span className="empty-state-decoration">❋</span>
          <h2>{t.preview}</h2>
          <p className="empty-state-hint">{t.previewHint}</p>
          <div className="empty-state-divider"></div>
          <p className="empty-state-quote">
            {language === "zh-CN"
              ? "「步履所及，皆为胜景。愿以此笺，伴君探寻世间风雅。」"
              : '"To travel, to experience and learn: that is to live." — Lauren Bacall'}
          </p>
        </div>
      </div>
    );
}