"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { AppShell } from "@/components/AppShell";
import { ComparisonChart } from "@/components/charts/ComparisonChart";
import { NarrativeBars } from "@/components/charts/NarrativeBars";
import { NetworkGraph } from "@/components/NetworkGraph";
import { DashboardSkeleton } from "@/components/Skeleton";
import { StatusBadge } from "@/components/StatusBadge";
import {
  getV3Comparar,
  getV3Grafo,
  getV3Narrativas,
  listPessoas,
  type Pessoa,
  type V3ComparacaoItem,
  type V3GrafoEdge,
  type V3GrafoNode,
  type V3Narrativa,
} from "@/lib/api";
import { useRequireAuth } from "@/components/AuthProvider";

export default function V3Page() {
  const router = useRouter();
  const { user, loading: authLoading } = useRequireAuth();
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [pessoas, setPessoas] = useState<Pessoa[]>([]);
  const [selecionadas, setSelecionadas] = useState<number[]>([]);
  const [comparacao, setComparacao] = useState<V3ComparacaoItem[]>([]);
  const [grafoNodes, setGrafoNodes] = useState<V3GrafoNode[]>([]);
  const [grafoEdges, setGrafoEdges] = useState<V3GrafoEdge[]>([]);
  const [grafoStats, setGrafoStats] = useState<Record<string, number> | null>(null);
  const [narrativas, setNarrativas] = useState<V3Narrativa[]>([]);

  async function carregarBase() {
    const pessoasResp = await listPessoas();
    setPessoas(pessoasResp.items);
    if (pessoasResp.items.length >= 2) {
      const ids = pessoasResp.items.slice(0, 2).map((p) => p.id);
      setSelecionadas(ids);
      await carregarV3(ids);
    }
  }

  async function carregarV3(ids: number[]) {
    if (ids.length < 2) return;

    const [comparar, grafo, narr] = await Promise.all([
      getV3Comparar(undefined, ids),
      getV3Grafo(undefined, ids.join(",")),
      getV3Narrativas(undefined, ids[0]),
    ]);

    setComparacao(comparar.items);
    setGrafoNodes(grafo.nodes);
    setGrafoEdges(grafo.edges);
    setGrafoStats(grafo.stats);
    setNarrativas(narr.items);
  }

  useEffect(() => {
    if (authLoading || !user) return;
    carregarBase()
      .catch((err) => setErro(err instanceof Error ? err.message : "Erro ao carregar V3"))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user, authLoading]);

  function togglePessoa(id: number) {
    setSelecionadas((prev) => {
      if (prev.includes(id)) return prev.filter((v) => v !== id);
      if (prev.length >= 8) return prev;
      return [...prev, id];
    });
  }

  async function onComparar() {
    if (selecionadas.length < 2) {
      setErro("Selecione ao menos 2 pessoas para comparar.");
      return;
    }
    setErro(null);
    setAnalyzing(true);
    try {
      await carregarV3(selecionadas);
    } catch (err) {
      setErro(err instanceof Error ? err.message : "Erro na análise V3");
    } finally {
      setAnalyzing(false);
    }
  }

  if (loading) {
    return (
      <AppShell title="Inteligência V3" onLogout={() => router.push("/login")}>
        <DashboardSkeleton />
      </AppShell>
    );
  }

  return (
    <AppShell
      title="Inteligência Avançada"
      subtitle="Grafo de conexões, comparativos e mapa de narrativas"
      badge="Módulo V3"
      onLogout={() => router.push("/login")}
    >
      {erro ? <p className="errorText errorBanner">{erro}</p> : null}

      <section className="card v3Selector">
        <div className="cardHeader">
          <div>
            <h2>Selecionar perfis</h2>
            <p className="mutedText">Escolha de 2 a 8 pessoas para análise cruzada</p>
          </div>
          <StatusBadge value={`${selecionadas.length} selecionadas`} tone="info" />
        </div>

        {pessoas.length === 0 ? (
          <div className="emptyState">Cadastre pessoas no painel primeiro.</div>
        ) : (
          <>
            <div className="checkboxGrid">
              {pessoas.map((p) => (
                <label key={p.id} className="checkboxItem">
                  <input
                    type="checkbox"
                    checked={selecionadas.includes(p.id)}
                    onChange={() => togglePessoa(p.id)}
                  />
                  <span>{p.nome}</span>
                </label>
              ))}
            </div>
            <button className="btnPrimary" type="button" onClick={onComparar} disabled={analyzing}>
              {analyzing ? "Processando inteligência..." : "Executar análise V3"}
            </button>
          </>
        )}
      </section>

      {grafoStats ? (
        <section className="kpiGrid">
          <article className="card kpiCard">
            <p className="kpiLabel">Nós no grafo</p>
            <p className="kpiValue">{grafoStats.total_nodes}</p>
          </article>
          <article className="card kpiCard">
            <p className="kpiLabel">Conexões</p>
            <p className="kpiValue">{grafoStats.total_edges}</p>
          </article>
          <article className="card kpiCard">
            <p className="kpiLabel">Menções analisadas</p>
            <p className="kpiValue">{grafoStats.mentions_analyzed}</p>
          </article>
        </section>
      ) : null}

      <section className="contentGrid">
        <article className="card card--wide">
          <div className="cardHeader">
            <div>
              <h2>Grafo de conexões</h2>
              <p className="mutedText">Relações entre pessoas, notícias, fontes e temas</p>
            </div>
          </div>
          <NetworkGraph nodes={grafoNodes} edges={grafoEdges} />
        </article>

        <article className="card card--wide">
          <div className="cardHeader">
            <div>
              <h2>Comparativo de sentimento</h2>
              <p className="mutedText">Positivas vs negativas por perfil</p>
            </div>
          </div>
          <ComparisonChart items={comparacao} />
        </article>

        <article className="card">
          <div className="cardHeader"><h2>Classificação IERP</h2></div>
          {comparacao.length === 0 ? (
            <div className="emptyState">Execute uma análise.</div>
          ) : (
            <ul className="dataList">
              {comparacao.map((item) => (
                <li key={item.pessoa_id} className="dataItem">
                  <div>
                    <span className="dataItemTitle">
                      <span className={`rankBadge${item.ranking === 1 ? " rankBadge--top" : ""}`}>
                        {item.ranking}
                      </span>
                      {item.nome}
                    </span>
                    <p className="dataItemMeta">
                      Pontuação {item.score_ierp} · {item.total_mencoes} menções · risco {item.risco_geral}
                    </p>
                  </div>
                  <StatusBadge
                    value={item.risco_geral}
                    tone={item.risco_geral === "alto" ? "danger" : item.risco_geral === "medio" ? "warning" : "success"}
                  />
                </li>
              ))}
            </ul>
          )}
        </article>

        <article className="card card--wide">
          <div className="cardHeader">
            <div>
              <h2>Mapa de narrativas</h2>
              <p className="mutedText">Polaridade por tema dominante</p>
            </div>
          </div>
          <NarrativeBars items={narrativas} />
        </article>
      </section>
    </AppShell>
  );
}
