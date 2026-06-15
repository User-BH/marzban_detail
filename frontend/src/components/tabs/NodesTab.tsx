"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useUI } from "@/lib/ui-context";
import { humanBytes } from "@/lib/format";
import type { NodeItem } from "@/lib/types";
import { StatusBadge, Spinner } from "@/components/ui";

export function NodesTab() {
  const { t } = useUI();
  const { data, isLoading } = useQuery({
    queryKey: ["nodes"],
    queryFn: () => api.get<{ available: boolean; nodes: NodeItem[] }>("/nodes"),
    refetchInterval: 8000,
  });

  if (isLoading) return <Spinner />;
  if (!data?.available)
    return <p className="text-amber-500">Nodes API not available in this Marzban version.</p>;

  return (
    <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
      {data.nodes.map((n) => (
        <div key={n.id} className="card space-y-2">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold">{n.name}</h3>
            <StatusBadge status={n.status} />
          </div>
          <div className="text-xs text-slate-500">#{n.id} · {n.address || "-"}</div>
          <div className="grid grid-cols-2 gap-2 text-sm">
            <div><span className="text-slate-500">Xray:</span> {n.xray_version || "-"}</div>
            <div><span className="text-slate-500">coef:</span> {n.usage_coefficient ?? "-"}</div>
            <div><span className="text-slate-500">↑</span> {humanBytes(n.uplink)}</div>
            <div><span className="text-slate-500">↓</span> {humanBytes(n.downlink)}</div>
          </div>
          {n.status === "error" && (
            <p className="text-xs text-rose-500">⚠ node disconnected / error</p>
          )}
        </div>
      ))}
    </div>
  );
}
