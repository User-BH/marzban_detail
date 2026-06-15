"use client";

import { useMemo, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useUI } from "@/lib/ui-context";
import type { User } from "@/lib/types";
import { StatusBadge, ProgressBar } from "./ui";
import { UserDrawer } from "./UserDrawer";

export function UsersTable({ users, queryKey }: { users: User[]; queryKey: unknown[] }) {
  const { t } = useUI();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [sortKey, setSortKey] = useState<keyof User>("username");
  const [asc, setAsc] = useState(true);
  const [page, setPage] = useState(0);
  const [drawer, setDrawer] = useState<User | null>(null);
  const pageSize = 20;

  const action = useMutation({
    mutationFn: ({ username, op }: { username: string; op: string }) =>
      api.post(`/users/${encodeURIComponent(username)}/${op}`),
    onSuccess: () => qc.invalidateQueries({ queryKey }),
  });

  const filtered = useMemo(() => {
    let rows = users;
    if (search) {
      const q = search.toLowerCase();
      rows = rows.filter(
        (u) => u.username.toLowerCase().includes(q) || u.service_name.toLowerCase().includes(q)
      );
    }
    rows = [...rows].sort((a, b) => {
      const av = a[sortKey] as any;
      const bv = b[sortKey] as any;
      if (av == null) return 1;
      if (bv == null) return -1;
      return (av > bv ? 1 : av < bv ? -1 : 0) * (asc ? 1 : -1);
    });
    return rows;
  }, [users, search, sortKey, asc]);

  const pageRows = filtered.slice(page * pageSize, page * pageSize + pageSize);
  const pages = Math.ceil(filtered.length / pageSize);

  function sortBy(k: keyof User) {
    if (k === sortKey) setAsc(!asc);
    else {
      setSortKey(k);
      setAsc(true);
    }
  }

  function copySub(u: User) {
    if (u.subscription_url) navigator.clipboard?.writeText(u.subscription_url);
  }

  const cols: { key: keyof User; label: string }[] = [
    { key: "username", label: "username" },
    { key: "status", label: "status" },
    { key: "online_count", label: "online" },
    { key: "active_ip_count", label: "ips" },
    { key: "used_traffic", label: "used" },
    { key: "usage_percent", label: "usagePct" },
    { key: "data_limit", label: "dataLimit" },
    { key: "days_left", label: "daysLeft" },
    { key: "admin", label: "owner" },
  ];

  return (
    <div className="card overflow-x-auto">
      <div className="mb-3 flex items-center justify-between gap-2">
        <input
          className="input max-w-xs"
          placeholder={t("search")}
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(0);
          }}
        />
        {search && (
          <span className="text-xs text-slate-500">{filtered.length}</span>
        )}
      </div>
      <table className="data">
        <thead>
          <tr>
            {cols.map((c) => (
              <th key={c.key as string} className="cursor-pointer" onClick={() => sortBy(c.key)}>
                {t(c.label)} {sortKey === c.key ? (asc ? "▲" : "▼") : ""}
              </th>
            ))}
            <th>{t("actions")}</th>
          </tr>
        </thead>
        <tbody>
          {pageRows.map((u) => (
            <tr key={u.username} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
              <td className="font-medium">
                {u.service_name}
                {u.ip_limit_enabled && <span className="ms-1 text-indigo-400" title="IP limit">●</span>}
              </td>
              <td><StatusBadge status={u.status} /></td>
              <td className={u.online_count > 0 ? "text-emerald-500 font-semibold" : ""}>
                {u.online_count}
              </td>
              <td title={u.active_ips.join(", ")}>{u.active_ip_count}</td>
              <td>{u.used_traffic_h}</td>
              <td><ProgressBar percent={u.usage_percent} /></td>
              <td>{u.data_limit_h}</td>
              <td className={u.days_left != null && u.days_left < 0 ? "text-rose-500" : ""}>
                {u.days_left ?? "∞"}
              </td>
              <td className="text-slate-500">{u.admin || "-"}</td>
              <td>
                <div className="flex gap-1">
                  <button className="btn-ghost !px-2 !py-1 text-xs" onClick={() => setDrawer(u)}>
                    {t("details")}
                  </button>
                  {u.status === "disabled" ? (
                    <button
                      className="btn-ghost !px-2 !py-1 text-xs"
                      onClick={() => action.mutate({ username: u.username, op: "enable" })}
                    >
                      {t("enable")}
                    </button>
                  ) : (
                    <button
                      className="btn-ghost !px-2 !py-1 text-xs"
                      onClick={() => action.mutate({ username: u.username, op: "disable" })}
                    >
                      {t("disable")}
                    </button>
                  )}
                </div>
              </td>
            </tr>
          ))}
          {pageRows.length === 0 && (
            <tr>
              <td colSpan={cols.length + 1} className="py-6 text-center text-slate-400">
                —
              </td>
            </tr>
          )}
        </tbody>
      </table>
      {pages > 1 && (
        <div className="mt-3 flex items-center justify-center gap-2 text-sm">
          <button className="btn-ghost" disabled={page === 0} onClick={() => setPage((p) => p - 1)}>
            ‹
          </button>
          <span>
            {page + 1} / {pages}
          </span>
          <button
            className="btn-ghost"
            disabled={page >= pages - 1}
            onClick={() => setPage((p) => p + 1)}
          >
            ›
          </button>
        </div>
      )}
      {drawer && (
        <UserDrawer
          user={drawer}
          onClose={() => setDrawer(null)}
          onReset={() => action.mutate({ username: drawer.username, op: "reset" })}
          onCopy={() => copySub(drawer)}
        />
      )}
    </div>
  );
}
