"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Admin } from "@/lib/types";
import { Login } from "@/components/Login";
import { Dashboard } from "@/components/Dashboard";
import { Spinner } from "@/components/ui";

export default function Home() {
  const [admin, setAdmin] = useState<Admin | null>(null);
  const [checked, setChecked] = useState(false);

  useEffect(() => {
    api
      .get<Admin>("/auth/me")
      .then(setAdmin)
      .catch(() => setAdmin(null))
      .finally(() => setChecked(true));
  }, []);

  if (!checked) return <Spinner />;
  if (!admin) return <Login onLogin={setAdmin} />;
  return <Dashboard admin={admin} onLogout={() => setAdmin(null)} />;
}
