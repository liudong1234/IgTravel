import React, { useState, useEffect, useRef } from "react";
import { MapPin, Loader2 } from "lucide-react";

interface AutocompleteInputProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  amapKey?: string;
  city?: string;
}

interface Suggestion {
  name: string;
  address: string;
  level?: string;
  adcode?: string;
  center?: string;
}

export function AutocompleteInput({
  label,
  value,
  onChange,
  placeholder,
  amapKey,
  city,
}: AutocompleteInputProps) {
  const [query, setQuery] = useState(value);
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isOpen, setIsOpen] = useState(false);
  const cacheRef = useRef(new Map<string, Suggestion[]>());
  const wrapperRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setQuery(value);
  }, [value]);

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (wrapperRef.current && !wrapperRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  useEffect(() => {
    const fetchSuggestions = async () => {
      const keyword = query.trim();

      if (keyword.length < 2) {
        setSuggestions([]);
        setIsOpen(false);
        return;
      }

      // 优先使用缓存
      const cached = cacheRef.current.get(keyword);
      if (cached) {
        setSuggestions(cached);
        setIsOpen(cached.length > 0);
        return;
      }

      setIsLoading(true);

      try {
        const params = new URLSearchParams({
          q: keyword,
          amap_key: amapKey || "",
        });

        if (city) {
          params.append("city", city);
        }

        const response = await fetch(
          `/api/travel/suggestions?${params.toString()}`
        );

        if (!response.ok) {
          return;
        }

        const data: Suggestion[] = await response.json();

        // 控制缓存大小（最多100条）
        if (cacheRef.current.size >= 100) {
          const firstKey = cacheRef.current.keys().next().value;
          if (firstKey) {
            cacheRef.current.delete(firstKey);
          }
        }

        // 写入缓存
        cacheRef.current.set(keyword, data);

        setSuggestions(data);
        setIsOpen(data.length > 0);
      } catch (error) {
        console.error("Failed to fetch suggestions:", error);
      } finally {
        setIsLoading(false);
      }
    };

    const timer = setTimeout(fetchSuggestions, 300);
    return () => clearTimeout(timer);
  }, [query, amapKey, city]);

  const handleSelect = (suggestion: { name: string; address: string }) => {
    onChange(suggestion.name);
    setQuery(suggestion.name);
    setIsOpen(false);
  };

  return (
    <div ref={wrapperRef} style={{ position: "relative" }}>
      <label>
        <span style={{ display: "flex", alignItems: "center", gap: "6px" }}>
          <MapPin size={16} /> {label}
        </span>
        <div style={{ position: "relative" }}>
          <input
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              onChange(e.target.value);
            }}
            placeholder={placeholder}
            style={{
              padding: "12px 16px",
              fontSize: "0.95rem",
            }}
          />
          {isLoading && (
            <div style={{
              position: "absolute",
              right: "12px",
              top: "50%",
              transform: "translateY(-50%)",
              color: "var(--glass-accent)",
              display: "grid",
              placeItems: "center",
            }}>
              <Loader2 size={14} className="animate-spin" />
            </div>
          )}
        </div>
      </label>

      {isOpen && suggestions.length > 0 && (
        <ul style={{
          position: "absolute",
          top: "100%",
          left: 0,
          right: 0,
          zIndex: 100,
          margin: "8px 0 0 0",
          padding: "6px",
          listStyle: "none",
          background: "var(--glass-bg)",
          backdropFilter: "blur(20px)",
          border: "1px solid var(--glass-border)",
          borderRadius: "var(--radius-sm)",
          boxShadow: "var(--glass-shadow)",
          maxHeight: "260px",
          overflowY: "auto",
        }}>
          {suggestions.map((s) => (
            <li
              key={s.adcode ?? s.address}
              onClick={() => handleSelect(s)}
              style={{
                padding: "10px 12px",
                cursor: "pointer",
                borderRadius: "8px",
                display: "flex",
                flexDirection: "column",
                gap: "2px",
              }}
            >
              <span style={{ fontWeight: 600 }}>{s.name}</span>
              <span style={{ fontSize: "0.75rem", opacity: 0.6 }}>
                {s.address}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
