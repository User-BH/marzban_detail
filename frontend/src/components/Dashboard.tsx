"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { useUI } from "@/lib/ui-context";
import type { Admin } from "@/lib/types";
import { OverviewTab } from "./tabs/OverviewTab";
import { UsersTab } from "./tabs/UsersTab";
import { NodesTab } from "./tabs/NodesTab";
import { TrafficTab } from "./tabs/TrafficTab";
import { LogsTab } from "./tabs/LogsTab";
import { IpLimitTab } from "./tabs/IpLimitTab";
import { SettingsTab } from "./tabs/SettingsTab";

type TabKey =
  | "overview"
  | "real_online"
  | "offline"
  | "active"
  | "disabled"
  | "limited_expired_onhold"
  | "unlimited"
  | "volume_limited"
  | "nodes"
  | "traffic"
  | "logs"
  | "ip_limit"
  | "settings";

const NAV: { key: TabKey; label: string }[] = [
  { key: "overview", label: "overview" },
  { key: "real_online", label: "realOnline" },
  { key: "offline", label: "offline" },
  { key: "active", label: "activeUsers" },
  { key: "disabled", label: "disabledUsers" },
  { key: "limited_expired_onhold", label: "limitedExpired" },
  { key: "unlimited", label: "unlimited" },
  { key: "volume_limited", label: "volumeLimited" },
  { key: "nodes", label: "nodes" },
  { key: "traffic", label: "trafficSystem" },
  { key: "logs", label: "xrayLogs" },
  { key: "ip_limit", label: "ipLimit" },
  { key: "settings", label: "settings" },
];

const USER_TABS: TabKey[] = [
  "real_online",
  "offline",
  "active",
  "disabled",
  "limited_expired_onhold",
  "unlimited",
  "volume_limited",
];

export function Dashboard({ admin, onLogout }: { admin: Admin; onLogout: () => void }) {
  const { t, lang, setLang, theme, toggleTheme } = useUI();
  const [tab, setTab] = useState<TabKey>("overview");

  async function logout() {
    await api.post("/auth/logout").catch(() => {});
    onLogout();
  }

  return (
    <div className="flex min-h-screen">
      <aside className="w-56 shrink-0 border-e border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
        <h1 className="mb-4 px-2 text-sm font-bold text-indigo-500">{t("appTitle")}</h1>
        <nav className="space-y-1">
          {NAV.map((n) => (
            <button
              key={n.key}
              onClick={() => setTab(n.key)}
              className={`block w-full rounded-lg px-3 py-2 text-start text-sm ${
                tab === n.key
                  ? "bg-indigo-600 text-white"
                  : "hover:bg-slate-100 dark:hover:bg-slate-800"
              }`}
            >
              {t(n.label)}
            </button>
          ))}
        </nav>
      </aside>

      <div className="flex flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-2 dark:border-slate-800 dark:bg-slate-900">
          <span className="text-sm font-medium">{t(NAV.find((n) => n.key === tab)!.label)}</span>
          <div className="flex items-center gap-2">
            <button className="btn-ghost" onClick={() => setLang(lang === "fa" ? "en" : "fa")}>
              {lang === "fa" ? "EN" : "فا"}
            </button>
            <button className="btn-ghost" onClick={toggleTheme}>
              {theme === "dark" ? "☀" : "☾"}
            </button>
            <span className="text-xs text-slate-500">{admin.username}</span>
            <button className="btn-ghost" onClick={logout}>
              {t("logout")}
            </button>
          </div>
        </header>

        <main className="flex-1 overflow-auto p-4">
          {tab === "overview" && <OverviewTab />}
          {USER_TABS.includes(tab) && <UsersTab tab={tab} />}
          {tab === "nodes" && <NodesTab />}
          {tab === "traffic" && <TrafficTab />}
          {tab === "logs" && <LogsTab />}
          {tab === "ip_limit" && <IpLimitTab isSudo={admin.is_sudo} />}
          {tab === "settings" && <SettingsTab isSudo={admin.is_sudo} />}
        </main>
      </div>
    </div>
  );
}
