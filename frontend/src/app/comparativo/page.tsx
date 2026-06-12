"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { AppShell } from "@/components/AppShell";
import { useRequireAuth } from "@/components/AuthProvider";
import { StatusBadge } from "@/components/StatusBadge";
import { DashboardSkeleton } from "@/components/Skeleton";
import { getComparativoTemporal, listPessoas, type ComparativoTemporal, type Pessoa } from "@/lib/api";

export default function ComparativoPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useRequireAuth();
  const [loading, setLoading] = useState(true);
  const [pessoas, setPessoas] = useState<Pessoa[]>([]);
  const [pessoaId, setPessoaId] = useState<number | null>(null);
  const [data, setData] = useState<ComparativoTemporal | null>(null);

  useEffect(() => {
    if (authLoading || !user) return;
    listPessoas(undefined, 1)
      .then((res) => {
        setPessoas(res.items);
        if (res.items[0]) setPessoaId(res.items[0].id);
      })
      .catch(() => router.push("/login"))
      .finally(() => setLoading(false));
  }, [user, authLoading, router]);

  useEffect(() => {
    if (!pessoaId) return;
    getComparativoTemporal(undefined, pessoaId).then(setData).catch(() => setData(null));
  }, [pessoaId]);

  if (authLoading || loading) {
    return (
      <AppShell title="Comparativo temporal" badge="Analytics" onLogout={() => router.push("/login")}>
        <DashboardSkeleton />
      </AppShell>
    );
  }

  return (
    <AppShell
      title="Comparativo temporal"
      subtitle="Mês atual vs. mês anterior"
      badge="Analytics"
      onLogout={() => router.push("/login")}
    >
      <div className="card form" style={{ marginBottom: "1rem" }}>
        <label className="field">
          <span>Pessoa</span>
          <select value={pessoaId ?? ""} onChange={(e) => setPessoaId(Number(e.target.value))}>
            {pessoas.map((p) => (
              <option key={p.id} value={p.id}>{p.nome}</option>
            ))}
          </select>
        </label>
      </div>

      {!data ? (
        <div className="emptyState card">Selecione uma pessoa para ver o comparativo.</div>
      ) : (
        <div className="grid2">
          <div className="card statCard">
            <p className="badge">{data.mes_atual.label}</p>
            <h3>Mês atual</h3>
            <p><strong>{data.mes_atual.total}</strong> menções</p>
            <p className="mutedText">{data.mes_atual.negativas} negativas ({data.mes_atual.taxa_negativa}%)</p>
          </div>
          <div className="card statCard">
            <p className="badge">{data.mes_anterior.label}</p>
            <h3>Mês anterior</h3>
            <p><strong>{data.mes_anterior.total}</strong> menções</p>
            <p className="mutedText">{data.mes_anterior.negativas} negativas ({data.mes_anterior.taxa_negativa}%)</p>
          </div>
          <div className="card statCard">
            <h3>Variação</h3>
            <p>Total: {data.variacao_total >= 0 ? "+" : ""}{data.variacao_total}</p>
            <p>Negativas: {data.variacao_negativas >= 0 ? "+" : ""}{data.variacao_negativas}</p>
            <StatusBadge
              value={data.tendencia}
              tone={data.tendencia === "piora" ? "danger" : data.tendencia === "melhora" ? "success" : "warning"}
            />
          </div>
          {pessoaId ? (
            <div className="card">
              <Link href={`/pessoas/${pessoaId}`} className="btnGhost">Ver perfil completo</Link>
            </div>
          ) : null}
        </div>
      )}
    </AppShell>
  );
}
