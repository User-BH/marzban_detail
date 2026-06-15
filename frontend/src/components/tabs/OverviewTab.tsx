"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useUI } from "@/lib/ui-context";
import { humanBytes, bps } from "@/lib/format";
import type { Overview } from "@/lib/types";
import { StatCard, Spinner } from "@/components/ui";

export function OverviewTab() {
  const { t } = useUI();
  const { data, isLoading, error } = useQuery({
    queryKey: ["overview"],
    queryFn: () => api.get<Overview>("/stats/overview"),
    refetchInterval: 3000,
  });

  if (isLoading) return <Spinner />;
  if (error) return <p className="text-rose-500">{(error as any).message}</p>;
  if (!data) return null;

  const s = data.summary;
  const sys = data.system;
  const memPct = sys.mem_total ? Math.round(((sys.mem_used || 0) / sys.mem_total) * 100) : 0;

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-6">
        <StatCard label={t("totalUsers")} value={s.total_users} />
        <StatCard label={t("active")} value={s.active} accent="text-emerald-500" />
        <StatCard label={t("disabled")} value={s.disabled} accent="text-slate-400" />
        <StatCard label={t("limited")} value={s.limited} accent="text-amber-500" />
        <StatCard label={t("expired")} value={s.expired} accent="text-rose-500" />
        <StatCard label={t("onHold")} value={s.on_hold} accent="text-sky-500" />
        <StatCard label={t("realOnlineUsers")} value={s.real_online} accent="text-emerald-500" />
        <StatCard label={t("offline")} value={s.offline_inactive} accent="text-slate-400" />
        <StatCard label={t("unlimited")} value={s.unlimited_volume} accent="text-indigo-500" />
        <StatCard label={t("volumeLimited")} value={s.volume_limited} />
        <StatCard label={t("configuredConn")} value={s.configured_connections} />
        <StatCard label={t("realActiveConn")} value={s.real_active_connections} accent="text-emerald-500" />
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-4">
        <StatCard label={t("totalUsage")} value={humanBytes(s.total_used_traffic)} />
        <StatCard
          label={t("cpu")}
          value={`${sys.cpu_usage ?? "-"}%`}
          sub={`${sys.cpu_cores ?? "-"} cores`}
          accent="text-indigo-500"
        />
        <StatCard
          label={t("ram")}
          value={`${humanBytes(sys.mem_used)}`}
          sub={`${memPct}% of ${humanBytes(sys.mem_total)}`}
        />
        <StatCard
          label={t("bandwidth")}
          value={`↓ ${bps(sys.incoming_bandwidth_speed)}`}
          sub={`↑ ${bps(sys.outgoing_bandwidth_speed)}`}
        />
      </div>

      <div className="card flex flex-wrap gap-6 text-sm">
        <div>
          <span className="text-slate-500">Marzban: </span>
          <b>{sys.version || "-"}</b>
        </div>
        <div>
          <span className="text-slate-500">Xray core: </span>
          <b>{data.core.version || "-"}</b>{" "}
          <span className={data.core.started ? "text-emerald-500" : "text-rose-500"}>
            {data.core.started ? "started" : "stopped"}
          </span>
        </div>
        {Object.entries(data.features)
          .filter(([, v]) => !v)
          .map(([k]) => (
            <span key={k} className="badge bg-amber-100 text-amber-700">
              {k} unavailable
            </span>
          ))}
      </div>
    </div>
  );
}
