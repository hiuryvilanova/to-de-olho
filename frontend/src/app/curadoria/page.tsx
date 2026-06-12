"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { AppShell } from "@/components/AppShell";
import { useRequireAuth } from "@/components/AuthProvider";
import { StatusBadge } from "@/components/StatusBadge";
import { DashboardSkeleton } from "@/components/Skeleton";
import { getCuradoriaPendentes, validarMencao, type CuradoriaItem } from "@/lib/api";
import { canWrite } from "@/lib/auth";

export default function CuradoriaPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useRequireAuth();
  const [loading, setLoading] = useState(true);
  const [items, setItems] = useState<CuradoriaItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);

  async function carregar(p = page) {
    const data = await getCuradoriaPendentes(undefined, p);
    setItems(data.items);
    setTotal(data.total);
    setPage(data.page);
  }

  useEffect(() => {
    if (authLoading || !user) return;
    carregar()
      .catch(() => router.push("/login"))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user, authLoading]);

  async function onValidar(id: number, validada: boolean) {
    await validarMencao(undefined, id, validada);
    await carregar(page);
  }

  if (authLoading || loading) {
    return (
      <AppShell title="Curadoria" badge="Validação" onLogout={() => router.push("/login")}>
        <DashboardSkeleton />
      </AppShell>
    );
  }

  return (
    <AppShell
      title="Curadoria de menções"
      subtitle="Valide ou rejeite menções identificadas automaticamente"
      badge="Validação"
      onLogout={() => router.push("/login")}
    >
      {items.length === 0 ? (
        <div className="emptyState card">Nenhuma menção pendente de validação.</div>
      ) : (
        <div className="stack">
          {items.map((item) => (
            <article key={item.id} className="card mentionCard">
              <div className="mentionCardHeader">
                <StatusBadge value={item.sentimento} />
                {item.risco ? <StatusBadge value={item.risco} tone="warning" /> : null}
                <span className="metaChip">Confiança: {item.confianca_identificacao || "—"}</span>
              </div>
              <h3>{item.noticia_titulo || "Sem título"}</h3>
              <p className="mutedText">{item.trecho_relevante}</p>
              <p className="mutedText">
                {item.fonte_nome || "Fonte desconhecida"}
                {item.noticia_url ? (
                  <>
                    {" · "}
                    <a href={item.noticia_url} target="_blank" rel="noreferrer">
                      Abrir notícia
                    </a>
                  </>
                ) : null}
              </p>
              {canWrite(user) ? (
                <div className="actionsInline">
                  <button className="btnPrimary" type="button" onClick={() => onValidar(item.id, true)}>
                    Confirmar
                  </button>
                  <button className="btnGhost" type="button" onClick={() => onValidar(item.id, false)}>
                    Rejeitar
                  </button>
                </div>
              ) : null}
            </article>
          ))}
        </div>
      )}

      {total > 20 ? (
        <div className="pagination">
          <button className="btnGhost" type="button" disabled={page <= 1} onClick={() => carregar(page - 1)}>
            Anterior
          </button>
          <span className="mutedText">Página {page}</span>
          <button className="btnGhost" type="button" disabled={page * 20 >= total} onClick={() => carregar(page + 1)}>
            Próxima
          </button>
        </div>
      ) : null}
    </AppShell>
  );
}
