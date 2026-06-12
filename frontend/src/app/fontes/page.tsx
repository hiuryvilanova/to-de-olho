"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { AppShell } from "@/components/AppShell";
import { useRequireAuth } from "@/components/AuthProvider";
import { StatusBadge } from "@/components/StatusBadge";
import { aplicarPesosFontes, getFontesRanking, type FonteRankingItem } from "@/lib/api";
import { canWrite } from "@/lib/auth";

export default function FontesPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useRequireAuth();
  const [ranking, setRanking] = useState<FonteRankingItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState<string | null>(null);

  useEffect(() => {
    if (authLoading || !user) return;
    getFontesRanking().then(setRanking).finally(() => setLoading(false));
  }, [user, authLoading]);

  async function onAplicar() {
    const result = await aplicarPesosFontes();
    setMsg(`${result.fontes_atualizadas} fontes atualizadas.`);
    setRanking(await getFontesRanking());
  }

  if (authLoading || loading) {
    return <AppShell title="Fontes" onLogout={() => router.push("/login")}><p className="mutedText">Carregando...</p></AppShell>;
  }

  return (
    <AppShell title="Fontes de mídia" subtitle="Ranking dinâmico e pesos sugeridos" badge="Fontes" onLogout={() => router.push("/login")}>
      {canWrite(user) ? (
        <div className="toolbarRow card">
          <button className="btnPrimary" type="button" onClick={onAplicar}>Aplicar pesos sugeridos</button>
          {msg ? <span className="mutedText">{msg}</span> : null}
        </div>
      ) : null}
      <ul className="dataList">
        {ranking.map((f, i) => (
          <li key={f.fonte_id} className="dataItem">
            <div>
              <span className="dataItemTitle">#{i + 1} {f.nome}</span>
              <p className="dataItemMeta">Pontuação {f.score_dinamico} · +{f.mencoes_positivas} / -{f.mencoes_negativas}</p>
            </div>
            <div className="actionsInline">
              <StatusBadge value={`atual ${f.peso_atual}`} tone="neutral" />
              <StatusBadge value={`sugerido ${f.peso_sugerido}`} tone="info" />
            </div>
          </li>
        ))}
      </ul>
    </AppShell>
  );
}
