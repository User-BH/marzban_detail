"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useUI } from "@/lib/ui-context";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="card space-y-3">
      <h3 className="font-semibold">{title}</h3>
      {children}
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block space-y-1">
      <span className="text-xs text-slate-500">{label}</span>
      {children}
    </label>
  );
}

export function SettingsTab({ isSudo }: { isSudo: boolean }) {
  const { t } = useUI();
  return (
    <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
      <ConnectionForm isSudo={isSudo} />
      <IpLimitForm isSudo={isSudo} />
      <TelegramForm isSudo={isSudo} />
      <LogForm isSudo={isSudo} />
    </div>
  );
}

function useMsg() {
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  return { msg, setMsg };
}

function ConnectionForm({ isSudo }: { isSudo: boolean }) {
  const { t } = useUI();
  const { msg, setMsg } = useMsg();
  const [form, setForm] = useState({ base_url: "", username: "", password: "", verify_ssl: true });
  const { data } = useQuery({
    queryKey: ["conn"],
    queryFn: () => api.get<any>("/settings/connection"),
  });
  useEffect(() => {
    if (data) setForm((f) => ({ ...f, base_url: data.base_url, username: data.username || "" }));
  }, [data]);

  async function save() {
    try {
      await api.put("/settings/connection", form);
      setMsg({ ok: true, text: "saved" });
    } catch (e: any) {
      setMsg({ ok: false, text: e.message });
    }
  }

  return (
    <Section title={t("marzbanUrl")}>
      <Field label="Base URL">
        <input
          className="input"
          placeholder="https://panel.example.com"
          value={form.base_url}
          onChange={(e) => setForm({ ...form, base_url: e.target.value })}
        />
      </Field>
      <Field label={t("username")}>
        <input className="input" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} />
      </Field>
      <Field label={t("password")}>
        <input
          type="password"
          className="input"
          placeholder={data?.has_token ? "•••• (set)" : ""}
          value={form.password}
          onChange={(e) => setForm({ ...form, password: e.target.value })}
        />
      </Field>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={form.verify_ssl}
          onChange={(e) => setForm({ ...form, verify_ssl: e.target.checked })}
        />
        verify SSL
      </label>
      {isSudo && <button className="btn-primary" onClick={save}>{t("save")}</button>}
      {msg && <p className={msg.ok ? "text-emerald-500 text-sm" : "text-rose-500 text-sm"}>{msg.text}</p>}
    </Section>
  );
}

function IpLimitForm({ isSudo }: { isSudo: boolean }) {
  const { t } = useUI();
  const { msg, setMsg } = useMsg();
  const [cfg, setCfg] = useState<any>(null);
  const { data } = useQuery({ queryKey: ["ip-cfg"], queryFn: () => api.get<any>("/settings/ip-limit") });
  useEffect(() => { if (data) setCfg(data); }, [data]);
  if (!cfg) return <Section title={t("ipLimit")}>…</Section>;

  const set = (k: string, v: any) => setCfg({ ...cfg, [k]: v });
  async function save() {
    try {
      await api.put("/settings/ip-limit", { value: cfg });
      setMsg({ ok: true, text: "saved" });
    } catch (e: any) {
      setMsg({ ok: false, text: e.message });
    }
  }

  return (
    <Section title={t("ipLimit")}>
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" checked={cfg.enabled} onChange={(e) => set("enabled", e.target.checked)} />
        enabled (global enforcement)
      </label>
      <div className="grid grid-cols-2 gap-2">
        <Field label="window (s)">
          <input type="number" className="input" value={cfg.detection_window_seconds}
            onChange={(e) => set("detection_window_seconds", +e.target.value)} />
        </Field>
        <Field label="grace (min)">
          <input type="number" className="input" value={cfg.warning_grace_minutes}
            onChange={(e) => set("warning_grace_minutes", +e.target.value)} />
        </Field>
        <Field label="block (min)">
          <input type="number" className="input" value={cfg.temporary_block_minutes}
            onChange={(e) => set("temporary_block_minutes", +e.target.value)} />
        </Field>
        <Field label="max violations">
          <input type="number" className="input" value={cfg.max_violations_before_permanent_block}
            onChange={(e) => set("max_violations_before_permanent_block", +e.target.value)} />
        </Field>
      </div>
      <Field label="action on violation">
        <select className="input" value={cfg.action_on_violation}
          onChange={(e) => set("action_on_violation", e.target.value)}>
          <option value="alert_only">alert_only</option>
          <option value="warn_then_block">warn_then_block</option>
          <option value="block_immediately">block_immediately</option>
        </select>
      </Field>
      <div className="flex flex-wrap gap-3 text-sm">
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={cfg.unblock_automatically}
            onChange={(e) => set("unblock_automatically", e.target.checked)} /> auto unblock
        </label>
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={cfg.test_mode} onChange={(e) => set("test_mode", e.target.checked)} /> test mode
        </label>
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={cfg.count_private_ips}
            onChange={(e) => set("count_private_ips", e.target.checked)} /> count private IPs
        </label>
      </div>
      {isSudo && <button className="btn-primary" onClick={save}>{t("save")}</button>}
      {msg && <p className={msg.ok ? "text-emerald-500 text-sm" : "text-rose-500 text-sm"}>{msg.text}</p>}
    </Section>
  );
}

function TelegramForm({ isSudo }: { isSudo: boolean }) {
  const { t } = useUI();
  const { msg, setMsg } = useMsg();
  const [form, setForm] = useState<any>(null);
  const { data } = useQuery({ queryKey: ["tg"], queryFn: () => api.get<any>("/telegram/settings") });
  useEffect(() => { if (data) setForm({ ...data, bot_token: "" }); }, [data]);
  if (!form) return <Section title="Telegram">…</Section>;
  const set = (k: string, v: any) => setForm({ ...form, [k]: v });

  async function save() {
    try {
      const body: any = { ...form };
      if (!body.bot_token) delete body.bot_token;
      await api.put("/telegram/settings", body);
      setMsg({ ok: true, text: "saved" });
    } catch (e: any) {
      setMsg({ ok: false, text: e.message });
    }
  }
  async function test() {
    try {
      const r = await api.post<any>("/telegram/test");
      setMsg({ ok: r.success, text: r.success ? "sent" : r.detail });
    } catch (e: any) {
      setMsg({ ok: false, text: e.message });
    }
  }

  return (
    <Section title="Telegram">
      <Field label={`bot token ${data?.has_bot_token ? `(set: ${data.bot_token_masked})` : ""}`}>
        <input className="input" placeholder="123:ABC..." value={form.bot_token}
          onChange={(e) => set("bot_token", e.target.value)} />
      </Field>
      <Field label="control channel id">
        <input className="input" placeholder="-100xxxxxxxxxx" value={form.control_channel_id || ""}
          onChange={(e) => set("control_channel_id", e.target.value)} />
      </Field>
      <Field label="support username">
        <input className="input" value={form.support_username || ""}
          onChange={(e) => set("support_username", e.target.value)} />
      </Field>
      <div className="flex flex-wrap gap-3 text-sm">
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={form.test_mode_enabled}
            onChange={(e) => set("test_mode_enabled", e.target.checked)} /> test mode
        </label>
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={form.send_to_user_enabled}
            onChange={(e) => set("send_to_user_enabled", e.target.checked)} /> send to user
        </label>
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={form.send_to_channel_enabled}
            onChange={(e) => set("send_to_channel_enabled", e.target.checked)} /> send to channel
        </label>
      </div>
      <Field label="warning template">
        <textarea className="input h-24" value={form.warning_message_template || ""}
          onChange={(e) => set("warning_message_template", e.target.value)} />
      </Field>
      {isSudo && (
        <div className="flex gap-2">
          <button className="btn-primary" onClick={save}>{t("save")}</button>
          <button className="btn-ghost" onClick={test}>{t("testTelegram")}</button>
        </div>
      )}
      {msg && <p className={msg.ok ? "text-emerald-500 text-sm" : "text-rose-500 text-sm"}>{msg.text}</p>}
    </Section>
  );
}

function LogForm({ isSudo }: { isSudo: boolean }) {
  const { t } = useUI();
  const { msg, setMsg } = useMsg();
  const [cfg, setCfg] = useState<any>(null);
  const { data } = useQuery({ queryKey: ["log-cfg"], queryFn: () => api.get<any>("/settings/log") });
  useEffect(() => { if (data) setCfg(data); }, [data]);
  if (!cfg) return <Section title="Log masking">…</Section>;
  const set = (k: string, v: any) => setCfg({ ...cfg, [k]: v });
  async function save() {
    try {
      await api.put("/settings/log", { value: cfg });
      setMsg({ ok: true, text: "saved" });
    } catch (e: any) {
      setMsg({ ok: false, text: e.message });
    }
  }
  return (
    <Section title="Log masking">
      <div className="flex flex-col gap-2 text-sm">
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={cfg.mask_tokens} onChange={(e) => set("mask_tokens", e.target.checked)} /> mask tokens
        </label>
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={cfg.mask_uuids} onChange={(e) => set("mask_uuids", e.target.checked)} /> mask UUIDs
        </label>
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={cfg.mask_subscription_links}
            onChange={(e) => set("mask_subscription_links", e.target.checked)} /> mask subscription links
        </label>
      </div>
      {isSudo && <button className="btn-primary" onClick={save}>{t("save")}</button>}
      {msg && <p className={msg.ok ? "text-emerald-500 text-sm" : "text-rose-500 text-sm"}>{msg.text}</p>}
    </Section>
  );
}
