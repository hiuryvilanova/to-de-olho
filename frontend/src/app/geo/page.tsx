"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { AppShell } from "@/components/AppShell";
import { useRequireAuth } from "@/components/AuthProvider";
import { DashboardSkeleton } from "@/components/Skeleton";
import { getGeoEstados, type GeoEstado } from "@/lib/api";

export default function GeoPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useRequireAuth();
  const [loading, setLoading] = useState(true);
  const [estados, setEstados] = useState<GeoEstado[]>([]);

  useEffect(() => {
    if (authLoading || !user) return;
    getGeoEstados()
      .then(setEstados)
      .catch(() => router.push("/login"))
      .finally(() => setLoading(false));
  }, [user, authLoading, router]);

  if (authLoading || loading) {
    return (
      <AppShell title="Mapa geográfico" badge="Geográfico" onLogout={() => router.push("/login")}>
        <DashboardSkeleton />
      </AppShell>
    );
  }

  return (
    <AppShell
      title="Distribuição geográfica"
      subtitle="Menções por estado (UF) das pessoas monitoradas"
      badge="Geográfico"
      onLogout={() => router.push("/login")}
    >
      {estados.length === 0 ? (
        <div className="emptyState card">Sem dados geográficos disponíveis.</div>
      ) : (
        <>
          <div className="card chartCard" style={{ height: 360 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={estados}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="estado" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="mencoes" fill="var(--accent)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="tableWrap card">
            <table className="dataTable">
              <thead>
                <tr>
                  <th>Estado</th>
                  <th>Menções</th>
                  <th>Participação</th>
                </tr>
              </thead>
              <tbody>
                {estados.map((row) => (
                  <tr key={row.estado}>
                    <td>{row.estado}</td>
                    <td>{row.mencoes}</td>
                    <td>{row.percentual}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </AppShell>
  );
}
