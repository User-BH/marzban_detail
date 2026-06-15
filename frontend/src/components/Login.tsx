"use client";

import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { useUI } from "@/lib/ui-context";
import type { Admin } from "@/lib/types";

export function Login({ onLogin }: { onLogin: (a: Admin) => void }) {
  const { t, lang, setLang } = useUI();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const admin = await api.post<Admin>("/auth/login", { username, password });
      onLogin(admin);
    } catch (err) {
      setError((err as ApiError).message || "login failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <form onSubmit={submit} className="card w-full max-w-sm space-y-4">
        <div className="flex items-center justify-between">
          <h1 className="text-lg font-bold">{t("appTitle")}</h1>
          <button
            type="button"
            className="btn-ghost"
            onClick={() => setLang(lang === "fa" ? "en" : "fa")}
          >
            {lang === "fa" ? "EN" : "فا"}
          </button>
        </div>
        <div className="space-y-1">
          <label className="text-xs text-slate-500">{t("username")}</label>
          <input className="input" value={username} onChange={(e) => setUsername(e.target.value)} />
        </div>
        <div className="space-y-1">
          <label className="text-xs text-slate-500">{t("password")}</label>
          <input
            type="password"
            className="input"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </div>
        {error && <p className="text-sm text-rose-500">{error}</p>}
        <button type="submit" className="btn-primary w-full" disabled={busy}>
          {busy ? t("loading") : t("login")}
        </button>
      </form>
    </div>
  );
}
