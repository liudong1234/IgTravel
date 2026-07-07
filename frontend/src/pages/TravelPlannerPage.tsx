import { FormEvent, useEffect, useMemo, useState } from "react";
import { CalendarDays, KeyRound, Languages, Send, Settings, Users, X } from "lucide-react";

import { createTravelPlan, TravelPlanResponse, UserApiSettings } from "../types/travel";
import { ItineraryResult } from "../components/ItineraryResult";
import { AutocompleteInput } from "../components/AutocompleteInput";
import CustomSelect from "../components/CustomSelect";

type DisplayLanguage = "en" | "zh-CN";

type StoredSettings = UserApiSettings & {
  display_language: DisplayLanguage;
};

const SETTINGS_STORAGE_KEY = "igtraval.userSettings";
const interestOptions = ["food", "history", "nature", "shopping", "family", "nightlife"];

const copy = {
  en: {
    title: "Bespoke Journey Chronicles",
    settings: "Aesthetic Settings",
    destination: "Target Destination",
    departureCity: "Departure City",
    start: "Commence Date",
    end: "Conclude Date",
    travelers: "Sojourners",
    budget: "Travel Philosophy",
    interests: "Passions & Pursuits",
    notes: "Personal Desires & Notes",
    notesPlaceholder: "Preferred pace, sanctuary lodging, culinary tastes, must-see havens...",
    create: "Draft Travel Chronicle",
    planning: "Weaving Chronicles...",
    provider: "Sovereign AI Provider",
    aiKey: "AI API Key",
    aiBaseUrl: "AI Endpoint Base URL",
    aiModel: "AI Intelligence Model",
    amapKey: "Amap Navigation Key",
    qweatherKey: "QWeather API Key",
    language: "Display Language",
    keyHint: "All keys reside securely within your browser vault and are only sent for rendering plans.",
    failed: "Sojourn orchestration failed.",
    budgetOptions: {
      budget: "Deliberate (Budget)",
      "mid-range": "Curated (Mid-range)",
      premium: "Indulgent (Premium)",
    },
    interests_labels: {
      food: "Gastronomy",
      history: "Heritage & Antiquity",
      nature: "Wilderness & Landscapes",
      shopping: "Curated Bazaars",
      family: "Kinship Leisure",
      nightlife: "Evening Soirees",
    },
  },
  "zh-CN": {
    title: "风雅行笺",
    settings: "行笺配置",
    destination: "心之所向 (目的地)",
    departureCity: "始发之地 (出发城)",
    start: "启程日期",
    end: "归期日期",
    travelers: "同游人数",
    budget: "旅宿格调",
    interests: "行旅雅趣 (兴趣)",
    notes: "备忘小注 (补充说明)",
    notesPlaceholder: "如：旅居区域、膳食偏好、步履节奏、必访胜景...",
    create: "生成风雅行笺",
    planning: "山海绘卷描绘中...",
    provider: "智能大模型底座",
    aiKey: "大模型 API 密钥",
    aiBaseUrl: "大模型 Base URL",
    aiModel: "智能语言模型",
    amapKey: "高德地图 API 密钥",
    qweatherKey: "和风天气 API 密钥",
    language: "行笺语言",
    keyHint: "密钥皆藏于本地，仅在启笔行笺时供鉴权，绝无外泄之虞。",
    failed: "行笺生成失败，请校验配置。",
    budgetOptions: {
      budget: "随兴简约 (经济)",
      "mid-range": "精致舒旅 (适中)",
      premium: "臻选奢华 (奢享)",
    },
    interests_labels: {
      food: "寻味美馔",
      history: "人文古迹",
      nature: "寄情山水",
      shopping: "市井寻珍",
      family: "阖家同游",
      nightlife: "良宵清游",
    },
  },
} satisfies Record<DisplayLanguage, Record<string, any>>;

function loadStoredSettings(): StoredSettings {
  const fallback: StoredSettings = {
    display_language: "en",
    ai_provider: "deepseek",
    ai_base_url: "https://api.deepseek.com",
    ai_model: "deepseek-v4-pro",
  };

  const raw = window.localStorage.getItem(SETTINGS_STORAGE_KEY);
  if (!raw) {
    return fallback;
  }

  try {
    return { ...fallback, ...JSON.parse(raw) };
  } catch {
    return fallback;
  }
}

function compactSettings(settings: StoredSettings): UserApiSettings {
  return {
    ai_provider: settings.ai_provider || undefined,
    ai_api_key: settings.ai_api_key || undefined,
    ai_base_url: settings.ai_base_url || undefined,
    ai_model: settings.ai_model || undefined,
    amap_api_key: settings.amap_api_key || undefined,
    qweather_api_key: settings.qweather_api_key || undefined,
  };
}

export function TravelPlannerPage() {
  const [destination, setDestination] = useState("Shanghai");
  const [departureCity, setDepartureCity] = useState("Beijing");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [travelers, setTravelers] = useState(2);
  const [budget, setBudget] = useState("mid-range");
  const [interests, setInterests] = useState<string[]>(["food", "history"]);
  const [notes, setNotes] = useState("");
  const [plan, setPlan] = useState<TravelPlanResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [settings, setSettings] = useState<StoredSettings>(() => loadStoredSettings());
  const [theme, setTheme] = useState<"light" | "dark" | "frosted">("light");

  const t = copy[settings.display_language];
  const resultLocale = settings.display_language;

  useEffect(() => {
    window.localStorage.setItem(SETTINGS_STORAGE_KEY, JSON.stringify(settings));
  }, [settings]);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  const languageOptions = useMemo(
    () => [
      { value: "en", label: "English" },
      { value: "zh-CN", label: "简体中文" },
    ],
    [],
  );

  const budgetOptions = [
    { value: 'budget', label: t.budgetOptions.budget },
    { value: 'mid-range', label: t.budgetOptions['mid-range'] },
    { value: 'premium', label: t.budgetOptions.premium },
  ];

  const providerOptions = [
    { value: 'deepseek', label: 'DeepSeek' },
    { value: 'nvidia', label: 'NVIDIA' },
    { value: 'openai', label: 'OpenAI' },
  ];

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsLoading(true);
    setError(null);

    try {
      const nextPlan = await createTravelPlan({
        destination,
        departure_city: departureCity || undefined,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        travelers,
        budget: budget || undefined,
        interests,
        notes: notes || undefined,
        response_language: settings.display_language,
        user_settings: compactSettings(settings),
      });
      setPlan(nextPlan);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : String(t.failed));
    } finally {
      setIsLoading(false);
    }
  }

  function toggleInterest(interest: string) {
    setInterests((current) =>
      current.includes(interest)
        ? current.filter((item) => item !== interest)
        : [...current, interest],
    );
  }

  function updateSettings(next: Partial<StoredSettings>) {
    setSettings((current) => ({ ...current, ...next }));
  }

  return (
    <main className="app-shell" lang={resultLocale}>
      <div className="top-right-actions">
        <div className="theme-switcher">
          {(["light", "dark", "frosted"] as const).map((mode) => (
            <button
              key={mode}
              className={`theme-btn ${theme === mode ? "active" : ""}`}
              onClick={() => setTheme(mode)}
              title={mode}
              style={{
                backgroundColor: mode === "light" ? "#fff" : mode === "dark" ? "#1a1a2e" : "#e0e0e0",
              }}
            />
          ))}
        </div>
        <div className="toolbar-divider" />
        <button
          className="icon-button"
          type="button"
          aria-label={String(t.settings)}
          title={String(t.settings)}
          onClick={() => setIsSettingsOpen(true)}
        >
          <Settings size={20} />
        </button>
      </div>

      {isSettingsOpen && (
        <div className="modal-overlay" onClick={() => setIsSettingsOpen(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-title-group">
                <h2>{String(t.settings)}</h2>
                <span>
                  <KeyRound size={14} /> {String(t.keyHint)}
                </span>
              </div>
              <button className="modal-close" onClick={() => setIsSettingsOpen(false)}>
                <X size={20} />
              </button>
            </div>

            <div className="modal-body">
              <div className="field">
                <label>
                  <Languages size={16} /> {String(t.language)}
                </label>
                <CustomSelect
                  value={settings.display_language ?? 'en'} // 提供默认值以防 undefined
                  onChange={(val) => updateSettings({ display_language: val as DisplayLanguage })}
                  options={languageOptions}
                />
              </div>

              <div className="form-grid">
                <div className="field">
                  <label>{String(t.provider)}</label>
                  <CustomSelect
                    value={settings.ai_provider ?? "deepseek"}
                    onChange={(val) => updateSettings({ ai_provider: val })}
                    options={providerOptions}
                  />
                </div>
                <label>
                  <span>{String(t.aiModel)}</span>
                  <input
                    value={settings.ai_model ?? ""}
                    onChange={(event) => updateSettings({ ai_model: event.target.value })}
                    placeholder="deepseek-v4-pro"
                  />
                </label>
              </div>

              <label>
                <span>{String(t.aiKey)}</span>
                <input
                  type="password"
                  autoComplete="off"
                  value={settings.ai_api_key ?? ""}
                  onChange={(event) => updateSettings({ ai_api_key: event.target.value })}
                />
              </label>

              <label>
                <span>{String(t.aiBaseUrl)}</span>
                <input
                  value={settings.ai_base_url ?? ""}
                  onChange={(event) => updateSettings({ ai_base_url: event.target.value })}
                  placeholder="https://api.deepseek.com"
                />
              </label>

              <div className="form-grid">
                <label>
                  <span>{String(t.amapKey)}</span>
                  <input
                    type="password"
                    autoComplete="off"
                    value={settings.amap_api_key ?? ""}
                    onChange={(event) => updateSettings({ amap_api_key: event.target.value })}
                  />
                </label>

                <label>
                  <span>{String(t.qweatherKey)}</span>
                  <input
                    type="password"
                    autoComplete="off"
                    value={settings.qweather_api_key ?? ""}
                    onChange={(event) => updateSettings({ qweather_api_key: event.target.value })}
                  />
                </label>
              </div>
            </div>
          </div>
        </div>
      )}

      <section className="glass-panel planner">
        <div className="planner-header">
          <p className="eyebrow">IgTraval</p>
          <h1>{String(t.title)}</h1>
        </div>

        <form className="planner-form" onSubmit={handleSubmit}>
          <div className="form-grid">
            <AutocompleteInput
              label={String(t.destination)}
              value={destination}
              onChange={setDestination}
              amapKey={settings.amap_api_key}
            />

            <AutocompleteInput
              label={String(t.departureCity)}
              value={departureCity}
              onChange={setDepartureCity}
              amapKey={settings.amap_api_key}
            />
          </div>

          <div className="form-grid">
            <label>
              <span>
                <CalendarDays size={16} /> {String(t.start)}
              </span>
              <input
                type="date"
                value={startDate}
                onChange={(event) => setStartDate(event.target.value)}
              />
            </label>
            <label>
              <span>
                <CalendarDays size={16} /> {String(t.end)}
              </span>
              <input
                type="date"
                value={endDate}
                onChange={(event) => setEndDate(event.target.value)}
              />
            </label>
          </div>

          <div className="form-grid">
            <label>
              <span>
                <Users size={16} /> {String(t.travelers)}
              </span>
              <input
                type="number"
                min="1"
                max="20"
                value={travelers}
                onChange={(event) => setTravelers(Number(event.target.value))}
              />
            </label>
            <label>
              <span>{String(t.budget)}</span>
              <CustomSelect
                value={budget}
                onChange={(val) => setBudget(val)}
                options={budgetOptions}
                placeholder={t.budgetOptions.budget}
              />
            </label>
          </div>

          <fieldset>
            <legend>{String(t.interests)}</legend>
            <div className="chips">
              {interestOptions.map((interest) => (
                <button
                  type="button"
                  className={interests.includes(interest) ? "chip selected" : "chip"}
                  key={interest}
                  onClick={() => toggleInterest(interest)}
                >
                  {String((t.interests_labels as Record<string, string>)?.[interest] || interest)}
                </button>
              ))}
            </div>
          </fieldset>

          <label>
            <span>{String(t.notes)}</span>
            <textarea
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
              placeholder={String(t.notesPlaceholder)}
              rows={4}
            />
          </label>

          {error ? <p className="error">{error}</p> : null}

          <button className="submit-button" disabled={isLoading || !destination.trim()} type="submit">
            <Send size={16} />
            {isLoading ? String(t.planning) : String(t.create)}
          </button>
        </form>
      </section>

      <section className="glass-panel results">
        <ItineraryResult language={settings.display_language} plan={plan} />
      </section>
    </main>
  );
}
