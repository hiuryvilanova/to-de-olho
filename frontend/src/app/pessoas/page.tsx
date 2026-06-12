"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { AppShell } from "@/components/AppShell";
import { useRequireAuth } from "@/components/AuthProvider";
import { IconSearch } from "@/components/Icons";
import { ScoreGauge } from "@/components/charts/ScoreGauge";
import { DashboardSkeleton } from "@/components/Skeleton";
import { StatusBadge } from "@/components/StatusBadge";
import { useDebounce } from "@/hooks/useDebounce";
import { listPessoasComResumo, type PessoaResumo } from "@/lib/api";

export default function PessoasPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useRequireAuth();
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebounce(search);
  const [resumos, setResumos] = useState<PessoaResumo[]>([]);

  useEffect(() => {
    if (authLoading || !user) return;
    setLoading(true);
    listPessoasComResumo(undefined, 1, debouncedSearch)
      .then(setResumos)
      .finally(() => setLoading(false));
  }, [user, authLoading, debouncedSearch]);

  if (authLoading || (loading && resumos.length === 0)) {
    return (
      <AppShell title="Pessoas" badge="Perfis" onLogout={() => router.push("/login")}>
        <DashboardSkeleton />
      </AppShell>
    );
  }

  return (
    <AppShell
      title="Pessoas monitoradas"
      subtitle="Perfis com índice IERP e análise de reputação"
      badge="Perfis"
      onLogout={() => router.push("/login")}
    >
      <div className="searchBar">
        <IconSearch />
        <input type="search" placeholder="Buscar por nome..." value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>

      {resumos.length === 0 ? (
        <div className="emptyState card" style={{ padding: "3rem" }}>Nenhuma pessoa encontrada.</div>
      ) : (
        <div className="personGrid">
          {resumos.map((resumo) => (
            <Link key={resumo.pessoa.id} href={`/pessoas/${resumo.pessoa.id}`} className="card personCard">
              <div className="personCardTop">
                <div className="personAvatar">{resumo.pessoa.nome.charAt(0)}</div>
                <div>
                  <h3>{resumo.pessoa.nome}</h3>
                  <p className="mutedText">
                    {resumo.pessoa.cargo || "Sem cargo"}
                    {resumo.pessoa.cidade ? ` · ${resumo.pessoa.cidade}` : ""}
                  </p>
                </div>
              </div>
              <div className="personCardStats">
                <ScoreGauge score={resumo.score_reputacional} size={100} />
                <div className="personCardMeta">
                  <StatusBadge value={resumo.risco_geral} tone={resumo.risco_geral === "alto" ? "danger" : resumo.risco_geral === "medio" ? "warning" : "success"} />
                  <span className="metaChip">{resumo.total_mencoes} menções</span>
                  {resumo.alertas_ativos > 0 ? <span className="metaChip">{resumo.alertas_ativos} alertas</span> : null}
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </AppShell>
  );
}
