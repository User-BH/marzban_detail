"use client";

import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "@/lib/api";
import { useUI } from "@/lib/ui-context";
import { humanBytes } from "@/lib/format";
import type { Overview } from "@/lib/types";
import { StatCard } from "@/components/ui";

type Point = { t: string; in: number; out: number; cpu: number; mem: number };

export function TrafficTab() {
  const { t } = useUI();
  const [series, setSeries] = useState<Point[]>([]);
  const seriesRef = useRef(series);
  seriesRef.current = series;

  const { data } = useQuery({
    queryKey: ["overview-traffic"],
    queryFn: () => api.get<Overview>("/stats/overview"),
    refetchInterval: 3000,
  });

  useEffect(() => {
    if (!data) return;
    const sys = data.system;
    const memPct = sys.mem_total ? ((sys.mem_used || 0) / sys.mem_total) * 100 : 0;
    const point: Point = {
      t: new Date().toLocaleTimeString(),
      in: Math.round((sys.incoming_bandwidth_speed || 0) / 1024 / 1024),
      out: Math.round((sys.outgoing_bandwidth_speed || 0) / 1024 / 1024),
      cpu: sys.cpu_usage || 0,
      mem: Math.round(memPct),
    };
    const next = [...seriesRef.current, point].slice(-120);
    setSeries(next);
  }, [data]);

  const sys = data?.system;

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <StatCard label="CPU" value={`${sys?.cpu_usage ?? "-"}%`} sub={`${sys?.cpu_cores ?? "-"} cores`} />
        <StatCard label="RAM" value={humanBytes(sys?.mem_used)} sub={`/ ${humanBytes(sys?.mem_total)}`} />
        <StatCard label="↓ In" value={`${humanBytes(sys?.incoming_bandwidth_speed)}/s`} />
        <StatCard label="↑ Out" value={`${humanBytes(sys?.outgoing_bandwidth_speed)}/s`} />
      </div>

      <div className="card">
        <h3 className="mb-2 text-sm font-semibold">{t("bandwidth")} (MB/s)</h3>
        <ResponsiveContainer width="100%" height={240}>
          <AreaChart data={series}>
            <CartesianGrid strokeDasharray="3 3" stroke="#33415533" />
            <XAxis dataKey="t" hide />
            <YAxis width={36} />
            <Tooltip />
            <Area type="monotone" dataKey="in" stroke="#22c55e" fill="#22c55e33" name="in" />
            <Area type="monotone" dataKey="out" stroke="#6366f1" fill="#6366f133" name="out" />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="card">
        <h3 className="mb-2 text-sm font-semibold">CPU / RAM (%)</h3>
        <ResponsiveContainer width="100%" height={220}>
          <LineChart data={series}>
            <CartesianGrid strokeDasharray="3 3" stroke="#33415533" />
            <XAxis dataKey="t" hide />
            <YAxis width={36} domain={[0, 100]} />
            <Tooltip />
            <Line type="monotone" dataKey="cpu" stroke="#f59e0b" dot={false} name="cpu" />
            <Line type="monotone" dataKey="mem" stroke="#06b6d4" dot={false} name="mem" />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
