"use client";

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useUI } from "@/lib/ui-context";
import { humanBytes } from "@/lib/format";
import type { User } from "@/lib/types";
import { UsersTable } from "@/components/UsersTable";
import { StatCard, Spinner } from "@/components/ui";

function VolumeLimitedSummary({ users }: { users: User[] }) {
  const { t } = useUI();
  const s = useMemo(() => {
    const total = users.length;
    const active = users.filter((u) => u.status === "active").length;
    const inactive = users.filter((u) => u.status !== "active").length;
    const totalLimit = users.reduce((acc, u) => acc + (u.data_limit || 0), 0);
    const totalUsed = users.reduce((acc, u) => acc + (u.used_traffic || 0), 0);
    const totalRemaining = Math.max(totalLimit - totalUsed, 0);
    const totalAllowed = users.reduce((acc, u) => acc + (u.ip_limit_value || 0), 0);
    return { total, active, inactive, totalLimit, totalUsed, totalRemaining, totalAllowed };
  }, [users]);

  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-7">
      <StatCard label={t("totalUsers")} value={s.total} />
      <StatCard label={t("active")} value={s.active} accent="text-emerald-500" />
      <StatCard label={t("inactive")} value={s.inactive} accent="text-slate-400" />
      <StatCard label={t("totalLimitVolume")} value={humanBytes(s.totalLimit)} />
      <StatCard label={t("totalUsage")} value={humanBytes(s.totalUsed)} accent="text-amber-500" />
      <StatCard label={t("totalRemaining")} value={humanBytes(s.totalRemaining)} accent="text-emerald-500" />
      <StatCard label={t("totalAllowedUsers")} value={s.totalAllowed} accent="text-indigo-500" />
    </div>
  );
}

function UnlimitedSummary({ users }: { users: User[] }) {
  const { t } = useUI();
  const s = useMemo(() => {
    const total = users.length;
    const active = users.filter((u) => u.status === "active").length;
    const inactive = users.filter((u) => u.status !== "active").length;
    const totalUsed = users.reduce((acc, u) => acc + (u.used_traffic || 0), 0);
    const totalAllowed = users.reduce((acc, u) => acc + (u.ip_limit_value || 0), 0);
    return { total, active, inactive, totalUsed, totalAllowed };
  }, [users]);

  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
      <StatCard label={t("totalUsers")} value={s.total} />
      <StatCard label={t("active")} value={s.active} accent="text-emerald-500" />
      <StatCard label={t("inactive")} value={s.inactive} accent="text-slate-400" />
      <StatCard label={t("totalUsage")} value={humanBytes(s.totalUsed)} accent="text-amber-500" />
      <StatCard label={t("totalAllowedUsers")} value={s.totalAllowed} accent="text-indigo-500" />
    </div>
  );
}

export function UsersTab({ tab }: { tab: string }) {
  const queryKey = ["users", tab];
  const { data, isLoading, error } = useQuery({
    queryKey,
    queryFn: () => api.get<{ total: number; users: User[] }>(`/stats/users?tab=${tab}`),
    refetchInterval: 8000,
  });

  if (isLoading) return <Spinner />;
  if (error) return <p className="text-rose-500">{(error as any).message}</p>;
  const users = data?.users || [];
  return (
    <div className="space-y-4">
      {tab === "volume_limited" && <VolumeLimitedSummary users={users} />}
      {tab === "unlimited" && <UnlimitedSummary users={users} />}
      <UsersTable users={users} queryKey={queryKey} />
    </div>
  );
}
