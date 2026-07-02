type SupportingNotesProps = {
  language: "en" | "zh-CN";
  tips: string[];
  assumptions: string[];
};

const copy = {
  en: {
    tips: "Sojourner Tips",
    assumptions: "Base Assumptions",
  },
  "zh-CN": {
    tips: "行旅锦囊",
    assumptions: "规划考量",
  },
};

export function SupportingNotes({
  language,
  tips,
  assumptions,
}: SupportingNotesProps) {
  const t = copy[language];

  return (
    <div className="supporting-notes">
      <div className="notes-card">
        <h3>{t.tips}</h3>
        <ul>
          {tips.map((tip, index) => (
            <li key={`tip-${index}`}>{tip}</li>
          ))}
        </ul>
      </div>

      {assumptions.length > 0 && (
        <div className="notes-card">
          <h3>{t.assumptions}</h3>
          <ul>
            {assumptions.map((assumption, index) => (
              <li key={`assumption-${index}`}>{assumption}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}