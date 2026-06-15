"use client";

import { useUI } from "@/lib/ui-context";
import { fromUnix } from "@/lib/format";
import type { User } from "@/lib/types";
import { StatusBadge } from "./ui";

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex justify-between gap-3 border-b border-slate-100 py-1.5 text-sm dark:border-slate-800">
      <span className="text-slate-500">{label}</span>
      <span className="font-medium text-end">{value}</span>
    </div>
  );
}

export function UserDrawer({
  user,
  onClose,
  onReset,
  onCopy,
}: {
  user: User;
  onClose: () => void;
  onReset: () => void;
  onCopy: () => void;
}) {
  const { t } = useUI();
  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-black/40" onClick={onClose}>
      <div
        className="h-full w-full max-w-md overflow-auto bg-white p-5 dark:bg-slate-900"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-bold">{user.service_name}</h2>
          <button className="btn-ghost" onClick={onClose}>✕</button>
        </div>
        <Row label="username" value={user.username} />
        <Row label={t("status")} value={<StatusBadge status={user.status} />} />
        <Row label={t("online")} value={user.online_count} />
        <Row label={t("ips")} value={user.active_ips.join(", ") || "-"} />
        <Row label={t("protocols")} value={user.protocols.join(", ") || "-"} />
        <Row label="inbounds" value={user.inbounds.join(", ") || "-"} />
        <Row label={t("used")} value={user.used_traffic_h} />
        <Row label="lifetime" value={user.lifetime_used_traffic_h} />
        <Row label={t("dataLimit")} value={user.data_limit_h} />
        <Row label={t("remaining")} value={user.remaining_traffic_h} />
        <Row label={t("usagePct")} value={user.usage_percent == null ? "∞" : `${user.usage_percent}%`} />
        <Row label={t("expire")} value={fromUnix(user.expire)} />
        <Row label={t("daysLeft")} value={user.days_left ?? "∞"} />
        <Row label={t("telegramId")} value={user.telegram_id ?? "-"} />
        <Row label={t("owner")} value={user.admin || "-"} />
        <Row label="IP limit" value={user.ip_limit_enabled ? `${user.ip_limit_value}` : "off"} />
        <Row label={t("violations")} value={user.ip_limit_violation_count} />

        <div className="mt-5 flex flex-wrap gap-2">
          <button className="btn-danger" onClick={onReset}>{t("reset")}</button>
          <button className="btn-ghost" onClick={onCopy}>{t("copyLink")}</button>
        </div>
      </div>
    </div>
  );
}
