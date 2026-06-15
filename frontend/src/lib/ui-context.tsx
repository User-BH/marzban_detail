"use client";

import { createContext, useContext, useEffect, useState } from "react";
import type { Lang } from "./i18n";
import { t as translate } from "./i18n";

type Theme = "dark" | "light";

type UIState = {
  lang: Lang;
  theme: Theme;
  setLang: (l: Lang) => void;
  toggleTheme: () => void;
  t: (key: string) => string;
};

const UIContext = createContext<UIState | null>(null);

export function UIProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("fa");
  const [theme, setTheme] = useState<Theme>("dark");

  useEffect(() => {
    const savedLang = (localStorage.getItem("lang") as Lang) || "fa";
    const savedTheme = (localStorage.getItem("theme") as Theme) || "dark";
    setLangState(savedLang);
    setTheme(savedTheme);
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "fa" ? "rtl" : "ltr";
    localStorage.setItem("lang", lang);
  }, [lang]);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
    localStorage.setItem("theme", theme);
  }, [theme]);

  const value: UIState = {
    lang,
    theme,
    setLang: setLangState,
    toggleTheme: () => setTheme((p) => (p === "dark" ? "light" : "dark")),
    t: (key: string) => translate(key, lang),
  };

  return <UIContext.Provider value={value}>{children}</UIContext.Provider>;
}

export function useUI(): UIState {
  const ctx = useContext(UIContext);
  if (!ctx) throw new Error("useUI must be used within UIProvider");
  return ctx;
}
