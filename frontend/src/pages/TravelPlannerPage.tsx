import { FormEvent, useEffect, useMemo, useState } from "react";
import { CalendarDays, KeyRound, Languages, MapPin, Send, Settings, Users } from "lucide-react";

import { createTravelPlan, TravelPlanResponse, UserApiSettings } from "../api/travel";
import { ItineraryResult } from "../components/ItineraryResult";

type DisplayLanguage = "en" | "zh-CN";

type StoredSettings = UserApiSettings & {
  display_language: DisplayLanguage;
};

const SETTINGS_STORAGE_KEY = "igtraval.userSettings";
const interestOptions = ["food", "history", "nature", "shopping", "family", "nightlife"];

const copy = {
  en: {
    title: "AI travel planner",
    settings: "Settings",
    destination: "Destination",
    departureCity: "Departure city",
    start: "Start",
    end: "End",
    travelers: "Travelers",
    budget: "Budget",
    interests: "Interests",
    notes: "Notes",
    notesPlaceholder: "Pace, hotel area, dietary needs, must-see places...",
    create: "Create plan",
    planning: "Planning...",
    provider: "AI provider",
    aiKey: "AI API key",
    aiBaseUrl: "AI base URL",
    aiModel: "AI model",
    amapKey: "Amap API key",
    language: "Language",
    keyHint: "Keys are stored in this browser and sent only with planning requests.",
    failed: "Failed to create travel plan.",
    budgetOptions: {
      budget: "Budget",
      "mid-range": "Mid-range",
      premium: "Premium",
    },
  },
  "zh-CN": {
    title: "AI 旅行规划",
    settings: "设置",
    destination: "目的地",
    departureCity: "出发城市",
    start: "开始日期",
    end: "结束日期",
    travelers: "人数",
    budget: "预算",
    interests: "兴趣",
    notes: "补充说明",
    notesPlaceholder: "节奏、酒店区域、饮食偏好、必去地点等...",
    create: "生成计划",
    planning: "规划中...",
    provider: "AI 服务商",
    aiKey: "AI API 密钥",
    aiBaseUrl: "AI Base URL",
    aiModel: "AI 模型",
    amapKey: "高德 API 密钥",
    language: "显示语言",
    keyHint: "密钥保存在当前浏览器，仅在生成规划时随请求发送。",
    failed: "生成旅行计划失败。",
    budgetOptions: {
      budget: "经济",
      "mid-range": "适中",
      premium: "高端",
    },
  },
} satisfies Record<DisplayLanguage, Record<string, unknown>>;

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
  };
}

export function TravelPlannerPage() {
  const [destination, setDestination] = useState("Tokyo");
  const [departureCity, setDepartureCity] = useState("Shanghai");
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

  const t = copy[settings.display_language];
  const resultLocale = settings.display_language;

  useEffect(() => {
    window.localStorage.setItem(SETTINGS_STORAGE_KEY, JSON.stringify(settings));
  }, [settings]);

  const languageOptions = useMemo(
    () => [
      { value: "en", label: "English" },
      { value: "zh-CN", label: "简体中文" },
    ],
    [],
  );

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
      <section className="planner">
        <div className="planner-header">
          <div>
            <p className="eyebrow">IgTraval</p>
            <h1>{String(t.title)}</h1>
          </div>
          <button
            className="icon-button"
            type="button"
            aria-label={String(t.settings)}
            title={String(t.settings)}
            onClick={() => setIsSettingsOpen((current) => !current)}
          >
            <Settings size={18} />
          </button>
        </div>

        {isSettingsOpen ? (
          <section className="settings-panel" aria-label={String(t.settings)}>
            <div className="settings-heading">
              <h2>{String(t.settings)}</h2>
              <span>
                <KeyRound size={15} /> {String(t.keyHint)}
              </span>
            </div>

            <label>
              <span>
                <Languages size={16} /> {String(t.language)}
              </span>
              <select
                value={settings.display_language}
                onChange={(event) =>
                  updateSettings({ display_language: event.target.value as DisplayLanguage })
                }
              >
                {languageOptions.map((language) => (
                  <option key={language.value} value={language.value}>
                    {language.label}
                  </option>
                ))}
              </select>
            </label>

            <div className="form-grid">
              <label>
                <span>{String(t.provider)}</span>
                <select
                  value={settings.ai_provider ?? "deepseek"}
                  onChange={(event) => updateSettings({ ai_provider: event.target.value })}
                >
                  <option value="deepseek">DeepSeek</option>
                  <option value="nvidia">NVIDIA</option>
                  <option value="openai">OpenAI</option>
                </select>
              </label>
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

            <label>
              <span>{String(t.amapKey)}</span>
              <input
                type="password"
                autoComplete="off"
                value={settings.amap_api_key ?? ""}
                onChange={(event) => updateSettings({ amap_api_key: event.target.value })}
              />
            </label>
          </section>
        ) : null}

        <form className="planner-form" onSubmit={handleSubmit}>
          <label>
            <span>
              <MapPin size={16} /> {String(t.destination)}
            </span>
            <input value={destination} onChange={(event) => setDestination(event.target.value)} />
          </label>

          <label>
            <span>
              <MapPin size={16} /> {String(t.departureCity)}
            </span>
            <input
              value={departureCity}
              onChange={(event) => setDepartureCity(event.target.value)}
            />
          </label>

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
              <select value={budget} onChange={(event) => setBudget(event.target.value)}>
                <option value="budget">{String(t.budgetOptions.budget)}</option>
                <option value="mid-range">{String(t.budgetOptions["mid-range"])}</option>
                <option value="premium">{String(t.budgetOptions.premium)}</option>
              </select>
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
                  {interest}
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

      <section className="results">
        <ItineraryResult language={settings.display_language} plan={plan} />
      </section>
    </main>
  );
}
