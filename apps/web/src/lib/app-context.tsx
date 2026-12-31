"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { DEFAULT_LOCALE, type LocaleCode } from "@/i18n/config";
import en from "../../messages/en.json";
import hi from "../../messages/hi.json";
import ta from "../../messages/ta.json";
import te from "../../messages/te.json";
import bn from "../../messages/bn.json";
import mr from "../../messages/mr.json";

const MESSAGES: Record<LocaleCode, typeof en> = { en, hi, ta, te, bn, mr };

export type AppMode = "beginner" | "intermediate" | "pro";
export type FontScale = "100" | "115" | "130";

interface AppState {
  locale: LocaleCode;
  setLocale: (l: LocaleCode) => void;
  t: typeof en;
  mode: AppMode;
  setMode: (m: AppMode) => void;
  theme: "light" | "dark";
  toggleTheme: () => void;
  highContrast: boolean;
  toggleHighContrast: () => void;
  lowDataMode: boolean;
  toggleLowDataMode: () => void;
  fontScale: FontScale;
  setFontScale: (s: FontScale) => void;
  online: boolean;
}

const AppContext = createContext<AppState | null>(null);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [locale, setLocaleState] = useState<LocaleCode>(DEFAULT_LOCALE);
  const [mode, setModeState] = useState<AppMode>("beginner");
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [highContrast, setHighContrast] = useState(false);
  const [lowDataMode, setLowDataMode] = useState(false);
  const [fontScale, setFontScaleState] = useState<FontScale>("100");
  const [online, setOnline] = useState(true);

  useEffect(() => {
    setOnline(navigator.onLine);
    const savedLocale = localStorage.getItem("tv_locale") as LocaleCode | null;
    if (savedLocale && savedLocale in MESSAGES) setLocaleState(savedLocale);
    const savedMode = localStorage.getItem("tv_mode") as AppMode | null;
    if (savedMode === "beginner" || savedMode === "intermediate" || savedMode === "pro") setModeState(savedMode);
    const savedTheme = localStorage.getItem("tv_theme");
    if (savedTheme === "dark") setTheme("dark");
    if (localStorage.getItem("tv_hc") === "1") setHighContrast(true);
    if (localStorage.getItem("tv_lowdata") === "1") setLowDataMode(true);
    const savedScale = localStorage.getItem("tv_font") as FontScale | null;
    if (savedScale === "100" || savedScale === "115" || savedScale === "130") setFontScaleState(savedScale);

    const onOnline = () => setOnline(true);
    const onOffline = () => setOnline(false);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);

    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  useEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = theme;
    root.dataset.contrast = highContrast ? "high" : "normal";
    root.style.fontSize = `${fontScale}%`;
    root.lang = locale;
  }, [theme, highContrast, fontScale, locale]);

  const setLocale = (l: LocaleCode) => {
    setLocaleState(l);
    localStorage.setItem("tv_locale", l);
  };
  const setMode = (m: AppMode) => {
    setModeState(m);
    localStorage.setItem("tv_mode", m);
  };
  const toggleTheme = () => {
    setTheme((prev) => {
      const next = prev === "light" ? "dark" : "light";
      localStorage.setItem("tv_theme", next);
      return next;
    });
  };
  const toggleHighContrast = () => {
    setHighContrast((prev) => {
      const next = !prev;
      localStorage.setItem("tv_hc", next ? "1" : "0");
      return next;
    });
  };
  const toggleLowDataMode = () => {
    setLowDataMode((prev) => {
      const next = !prev;
      localStorage.setItem("tv_lowdata", next ? "1" : "0");
      return next;
    });
  };
  const setFontScale = (s: FontScale) => {
    setFontScaleState(s);
    localStorage.setItem("tv_font", s);
  };

  return (
    <AppContext.Provider
      value={{
        locale,
        setLocale,
        t: MESSAGES[locale],
        mode,
        setMode,
        theme,
        toggleTheme,
        highContrast,
        toggleHighContrast,
        lowDataMode,
        toggleLowDataMode,
        fontScale,
        setFontScale,
        online,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}
