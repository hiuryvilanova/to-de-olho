"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { AppShell } from "@/components/AppShell";
import { useRequireAuth } from "@/components/AuthProvider";
import { DashboardSkeleton } from "@/components/Skeleton";
import { StatusBadge } from "@/components/StatusBadge";
import {
  getAlertas,
  marcarAlertaLido,
  marcarTodosAlertasLidos,
  type AlertaItem,
} from "@/lib/api";
import { traduzirTipoAlerta } from "@/lib/labels";

export default function AlertasPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useRequireAuth();
  const [loading, setLoading] = useState(true);
  const [alertas, setAlertas] = useState<AlertaItem[]>([]);
  const [total, setTotal] = useState(0);
  const [filtro, setFiltro] = useState<"todos" | "nao_lidos" | "alto">("todos");

  async function carregar() {
    const data = await getAlertas(undefined, {
      apenasNaoLidos: filtro === "nao_lidos",
      severidade: filtro === "alto" ? "alto" : undefined,
    });
    setAlertas(data.items);
    setTotal(data.total);
  }

  useEffect(() => {
    if (authLoading || !user) return;
    carregar().finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filtro, user, authLoading]);

  if (authLoading || loading) {
    return (
      <AppShell title="Alertas" onLogout={() => router.push("/login")}>
        <DashboardSkeleton />
      </AppShell>
    );
  }

  const naoLidos = alertas.filter((a) => !a.lido).length;

  return (
    <AppShell
      title="Central de alertas"
      subtitle={`${total} alertas no total · ${naoLidos} não lidos`}
      badge="Alertas"
      alertCount={naoLidos}
      onLogout={() => router.push("/login")}
      headerActions={
        <button
          className="btnGhost"
          type="button"
          onClick={async () => {
            await marcarTodosAlertasLidos();
            await carregar();
          }}
        >
          Marcar todos lidos
        </button>
      }
    >
      <div className="filterPills">
        {([
          ["todos", "Todos"],
          ["nao_lidos", "Não lidos"],
          ["alto", "Severidade alta"],
        ] as const).map(([key, label]) => (
          <button
            key={key}
            className={`btnSoft${filtro === key ? " active" : ""}`}
            type="button"
            onClick={() => setFiltro(key)}
          >
            {label}
          </button>
        ))}
      </div>

      {alertas.length === 0 ? (
        <div className="emptyState card" style={{ padding: "3rem" }}>
          Nenhum alerta com os filtros selecionados.
        </div>
      ) : (
        <div className="alertGrid">
          {alertas.map((alerta) => (
            <article
              key={alerta.id}
              className={`card alertCard${!alerta.lido ? " alertCard--unread" : ""}${alerta.severidade === "alto" ? " alertCard--critical" : ""}`}
            >
              <div className="alertCardHeader">
                <StatusBadge value={alerta.severidade || "medio"} tone={alerta.severidade === "alto" ? "danger" : "warning"} />
                <StatusBadge value={alerta.lido ? "lido" : "novo"} />
              </div>
              <h3>{alerta.titulo}</h3>
              {alerta.descricao ? <p className="mutedText">{alerta.descricao}</p> : null}
              <div className="alertCardFooter">
                <span className="dataItemMeta">
                  {traduzirTipoAlerta(alerta.tipo ?? "")} · Pessoa #{alerta.pessoa_id} ·{" "}
                  {new Date(alerta.criado_em).toLocaleString("pt-BR")}
                </span>
                {!alerta.lido ? (
                  <button
                    className="btnSoft"
                    type="button"
                    onClick={async () => {
                      await marcarAlertaLido(alerta.id);
                      await carregar();
                    }}
                  >
                    Marcar lido
                  </button>
                ) : null}
              </div>
            </article>
          ))}
        </div>
      )}
    </AppShell>
  );
}
