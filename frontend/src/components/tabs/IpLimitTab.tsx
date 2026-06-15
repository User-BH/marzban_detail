"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useUI } from "@/lib/ui-context";
import { timeAgo } from "@/lib/format";
import type { IpLimitService } from "@/lib/types";
import { StatusBadge, Spinner } from "@/components/ui";

const FILTERS = [
  "all",
  "violating_now",
  "warning_sent",
  "blocked",
  "missing_telegram_id",
  "invalid_note",
  "whitelisted",
];

export function IpLimitTab({ isSudo }: { isSudo: boolean }) {
  const { t } = useUI();
  const qc = useQueryClient();
  const [filter, setFilter] = useState("all");
  const queryKey = ["ip-limit", filter];

  const { data, isLoading } = useQuery({
    queryKey,
    queryFn: () =>
      api.get<{ total: number; services: IpLimitService[] }>(
        `/ip-limit/services?filter=${filter}`
      ),
    refetchInterval: 5000,
  });

  const act = useMutation({
    mutationFn: ({ id, op, q }: { id: number; op: string; q?: string }) =>
      api.post(`/ip-limit/services/${id}/${op}${q || ""}`),
    onSuccess: () => qc.invalidateQueries({ queryKey }),
  });

  const patch = useMutation({
    mutationFn: ({ id, body }: { id: number; body: object }) =>
      api.patch(`/ip-limit/services/${id}`, body),
    onSuccess: () => qc.invalidateQueries({ queryKey }),
  });

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        {FILTERS.map((f) => (
          <button
            key={f}
            className={`btn ${filter === f ? "btn-primary" : "btn-ghost"}`}
            onClick={() => setFilter(f)}
          >
            {f}
          </button>
        ))}
      </div>

      {isLoading ? (
        <Spinner />
      ) : (
        <div className="card overflow-x-auto">
          <table className="data">
            <thead>
              <tr>
                <th>{t("service")}</th>
                <th>{t("telegramId")}</th>
                <th>{t("allowed")}</th>
                <th>{t("ips")}</th>
                <th>{t("status")}</th>
                <th>{t("violations")}</th>
                <th>blocked until</th>
                <th>{t("actions")}</th>
              </tr>
            </thead>
            <tbody>
              {(data?.services || []).map((s) => (
                <tr key={s.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
                  <td className="font-medium">
                    {s.service_name || s.marzban_username}
                    {!s.note_valid && (
                      <span className="ms-1 badge bg-rose-100 text-rose-700">no note</span>
                    )}
                  </td>
                  <td className="text-slate-500">{s.telegram_id ?? "-"}</td>
                  <td>
                    <span className={s.override_allowed_users != null ? "text-indigo-500" : ""}>
                      {s.effective_allowed_users ?? "-"}
                    </span>
                  </td>
                  <td
                    className={
                      s.effective_allowed_users != null &&
                      s.current_unique_ips > s.effective_allowed_users
                        ? "font-bold text-rose-500"
                        : ""
                    }
                    title={s.connected_ips.join(", ")}
                  >
                    {s.current_unique_ips}
                  </td>
                  <td><StatusBadge status={s.violation_status} /></td>
                  <td>{s.violation_count}</td>
                  <td className="text-xs text-slate-500">
                    {s.blocked_until ? timeAgo(s.blocked_until) : "-"}
                  </td>
                  <td>
                    <div className="flex flex-wrap gap-1">
                      <button
                        className="btn-ghost !px-2 !py-1 text-xs"
                        onClick={() => patch.mutate({ id: s.id, body: { enabled: !s.enabled } })}
                      >
                        {s.enabled ? t("disable") : t("enable")}
                      </button>
                      <button
                        className="btn-ghost !px-2 !py-1 text-xs"
                        onClick={() =>
                          patch.mutate({ id: s.id, body: { whitelisted: !s.whitelisted } })
                        }
                      >
                        {s.whitelisted ? "unwhitelist" : t("whitelist")}
                      </button>
                      {isSudo && (
                        <>
                          <button
                            className="btn-ghost !px-2 !py-1 text-xs"
                            onClick={() => act.mutate({ id: s.id, op: "test-warning" })}
                          >
                            {t("testWarning")}
                          </button>
                          <button
                            className="btn-ghost !px-2 !py-1 text-xs"
                            onClick={() => act.mutate({ id: s.id, op: "unblock" })}
                          >
                            {t("unblock")}
                          </button>
                          <button
                            className="btn-ghost !px-2 !py-1 text-xs"
                            onClick={() => act.mutate({ id: s.id, op: "reset-violations" })}
                          >
                            {t("resetViolations")}
                          </button>
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {(data?.services || []).length === 0 && (
                <tr>
                  <td colSpan={8} className="py-6 text-center text-slate-400">
                    —
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
