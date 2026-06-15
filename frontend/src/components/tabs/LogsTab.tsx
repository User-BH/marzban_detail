"use client";

import { useEffect, useRef, useState } from "react";
import { wsToken } from "@/lib/api";
import { useUI } from "@/lib/ui-context";

type LogMsg = { node_id: number; line: string; parsed: Record<string, any> };

export function LogsTab() {
  const { t } = useUI();
  const [lines, setLines] = useState<LogMsg[]>([]);
  const [filter, setFilter] = useState({ service: "", ip: "", node: "" });
  const [connected, setConnected] = useState(false);
  const [paused, setPaused] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const pausedRef = useRef(paused);
  pausedRef.current = paused;

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const token = await wsToken();
        if (!active) return;
        const params = new URLSearchParams({ token });
        if (filter.service) params.set("service", filter.service);
        if (filter.ip) params.set("ip", filter.ip);
        if (filter.node) params.set("node", filter.node);
        const proto = location.protocol === "https:" ? "wss" : "ws";
        const ws = new WebSocket(`${proto}://${location.host}/api/logs/stream?${params}`);
        wsRef.current = ws;
        ws.onopen = () => setConnected(true);
        ws.onclose = () => setConnected(false);
        ws.onmessage = (e) => {
          if (pausedRef.current) return;
          try {
            const msg = JSON.parse(e.data) as LogMsg;
            setLines((prev) => [...prev.slice(-500), msg]);
          } catch {
            /* ignore */
          }
        };
      } catch {
        setConnected(false);
      }
    })();
    return () => {
      active = false;
      wsRef.current?.close();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filter.service, filter.ip, filter.node]);

  return (
    <div className="card flex h-[75vh] flex-col">
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <span className={`badge ${connected ? "bg-emerald-100 text-emerald-700" : "bg-rose-100 text-rose-700"}`}>
          {connected ? "● live" : "○ disconnected"}
        </span>
        <input
          className="input max-w-[10rem]"
          placeholder="service/email"
          value={filter.service}
          onChange={(e) => setFilter((f) => ({ ...f, service: e.target.value }))}
        />
        <input
          className="input max-w-[8rem]"
          placeholder="ip"
          value={filter.ip}
          onChange={(e) => setFilter((f) => ({ ...f, ip: e.target.value }))}
        />
        <input
          className="input max-w-[6rem]"
          placeholder="node"
          value={filter.node}
          onChange={(e) => setFilter((f) => ({ ...f, node: e.target.value }))}
        />
        <button className="btn-ghost" onClick={() => setPaused((p) => !p)}>
          {paused ? "▶" : "⏸"}
        </button>
        <button className="btn-ghost" onClick={() => setLines([])}>
          clear
        </button>
      </div>
      <div className="flex-1 overflow-auto rounded-lg bg-slate-950 p-3 font-mono text-xs text-slate-300">
        {lines.map((l, i) => (
          <div key={i} className="whitespace-pre-wrap break-all leading-relaxed">
            <span className="text-indigo-400">[n{l.node_id}]</span>{" "}
            {l.parsed?.service_name && (
              <span className="text-emerald-400">{l.parsed.service_name} </span>
            )}
            {l.line}
          </div>
        ))}
        {lines.length === 0 && <div className="text-slate-600">{t("loading")}</div>}
      </div>
    </div>
  );
}
