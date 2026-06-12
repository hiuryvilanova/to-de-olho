"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { AppShell } from "@/components/AppShell";
import { IconArrowRight, IconSearch } from "@/components/Icons";
import { ScoreGauge } from "@/components/charts/ScoreGauge";
import { DashboardSkeleton } from "@/components/Skeleton";
import { StatusBadge } from "@/components/StatusBadge";
import {
  createPessoa,
  formatColetaStatus,
  getAlertas,
  getDashboardResumo,
  getFontesRanking,
  getPessoaResumo,
  getTarefa,
  listPessoas,
  marcarAlertaLido,
  marcarTodosAlertasLidos,
  triggerColeta,
  type AlertaItem,
  type DashboardResumo,
  type FonteRankingItem,
  type Pessoa,
  type PessoaResumo,
} from "@/lib/api";
import { useRequireAuth } from "@/components/AuthProvider";
import { traduzirTipoAlerta, traduzirSeveridade } from "@/lib/labels";

type ColetaStatus = Record<number, string>;

export default function DashboardPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useRequireAuth();
  const [loading, setLoading] = useState(true);
  const [erro, setErro] = useState<string | null>(null);
  const [pessoas, setPessoas] = useState<Pessoa[]>([]);
  const [resumo, setResumo] = useState<DashboardResumo | null>(null);
  const [destaque, setDestaque] = useState<PessoaResumo | null>(null);
  const [alertas, setAlertas] = useState<AlertaItem[]>([]);
  const [fontesRanking, setFontesRanking] = useState<FonteRankingItem[]>([]);
  const [coletaStatus, setColetaStatus] = useState<ColetaStatus>({});
  const [autoRefresh, setAutoRefresh] = useState(true);

  const [nome, setNome] = useState("");
  const [cidade, setCidade] = useState("");
  const [cargo, setCargo] = useState("");
  const [keywords, setKeywords] = useState("");

  async function carregarDados() {
    const [pessoasData, resumoData, alertasData, ranking] = await Promise.all([
      listPessoas(),
      getDashboardResumo(),
      getAlertas(undefined, { apenasNaoLidos: false }),
      getFontesRanking(),
    ]);
    setPessoas(pessoasData.items);
    setResumo(resumoData);
    setAlertas(alertasData.items.slice(0, 6));
    setFontesRanking(ranking.slice(0, 6));

    if (pessoasData.items.length > 0) {
      const resumoPessoa = await getPessoaResumo(undefined, pessoasData.items[0].id);
      setDestaque(resumoPessoa);
    } else {
      setDestaque(null);
    }
  }

  useEffect(() => {
    if (authLoading || !user) return;
    carregarDados()
      .catch((err) => setErro(err instanceof Error ? err.message : "Falha ao carregar dados"))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user, authLoading]);

  useEffect(() => {
    if (!autoRefresh) return;
    const interval = setInterval(() => carregarDados().catch(() => {}), 30000);
    return () => clearInterval(interval);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoRefresh]);

  async function onCreatePessoa(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErro(null);
    try {
      await createPessoa(undefined, {
        nome,
        cidade,
        cargo,
        palavras_chave: keywords.split(",").map((k) => k.trim()).filter(Boolean),
      });
      setNome("");
      setCidade("");
      setCargo("");
      setKeywords("");
      await carregarDados();
    } catch (err) {
      setErro(err instanceof Error ? err.message : "Erro ao criar pessoa");
    }
  }

  async function onColetar(pessoaId: number) {
    setColetaStatus((prev) => ({ ...prev, [pessoaId]: "coletando..." }));
    try {
      const payload = await triggerColeta(undefined, pessoaId);
      if (payload.status === "concluida" || payload.status === "falha") {
        setColetaStatus((prev) => ({
          ...prev,
          [pessoaId]: formatColetaStatus(
            payload.status,
            payload.noticias_encontradas,
            payload.noticias_novas,
          ),
        }));
      } else {
        setColetaStatus((prev) => ({ ...prev, [pessoaId]: "executando..." }));
        for (let i = 0; i < 20; i += 1) {
          const tarefa = await getTarefa(undefined, payload.tarefa_id);
          setColetaStatus((prev) => ({
            ...prev,
            [pessoaId]: formatColetaStatus(
              tarefa.status,
              tarefa.noticias_encontradas,
              tarefa.noticias_novas,
            ),
          }));
          if (tarefa.status === "concluida" || tarefa.status === "falha") break;
          await new Promise((resolve) => setTimeout(resolve, 2000));
        }
      }
      await carregarDados();
    } catch (err) {
      setColetaStatus((prev) => ({ ...prev, [pessoaId]: "falha" }));
      setErro(err instanceof Error ? err.message : "Erro ao disparar coleta");
    }
  }

  async function onMarcarAlertaLido(alertaId: number) {
    await marcarAlertaLido(alertaId);
    await carregarDados();
  }

  if (authLoading || loading) {
    return (
      <AppShell title="Visão geral" badge="Painel" onLogout={() => router.push("/login")}>
        <DashboardSkeleton />
      </AppShell>
    );
  }

  return (
    <AppShell
      title="Visão geral"
      subtitle="Monitoramento em tempo real da reputação pública"
      badge="Painel"
      alertCount={resumo?.alertas_ativos ?? 0}
      onLogout={() => router.push("/login")}
      headerActions={
        <>
          <button
            className={`btnSoft${autoRefresh ? " active" : ""}`}
            type="button"
            onClick={() => setAutoRefresh((v) => !v)}
          >
            Atualização automática: {autoRefresh ? "ligada" : "desligada"}
          </button>
          <button className="btnGhost" type="button" onClick={() => carregarDados()}>
            Atualizar
          </button>
        </>
      }
    >
      {erro ? <p className="errorText errorBanner">{erro}</p> : null}

      <section className="kpiGrid">
        <article className="card kpiCard kpiCard--animated">
          <p className="kpiLabel">Pessoas monitoradas</p>
          <p className="kpiValue">{resumo?.pessoas_total ?? 0}</p>
        </article>
        <article className="card kpiCard kpiCard--animated">
          <p className="kpiLabel">Notícias coletadas</p>
          <p className="kpiValue">{resumo?.noticias_total ?? 0}</p>
        </article>
        <article className="card kpiCard kpiCard--animated">
          <p className="kpiLabel">Menções analisadas</p>
          <p className="kpiValue">{resumo?.mencoes_total ?? 0}</p>
        </article>
        <article className="card kpiCard kpiCard--alert kpiCard--animated">
          <p className="kpiLabel">Alertas ativos</p>
          <p className="kpiValue">{resumo?.alertas_ativos ?? 0}</p>
        </article>
      </section>

      {destaque ? (
        <section className="card highlightCard">
          <div className="highlightCardInner">
            <div>
              <p className="badge">Destaque</p>
              <h2>{destaque.pessoa.nome}</h2>
              <p className="mutedText">
                {destaque.pessoa.cargo || "Sem cargo"}
                {destaque.pessoa.cidade ? ` · ${destaque.pessoa.cidade}` : ""}
              </p>
              <div className="highlightMeta">
                <StatusBadge value={destaque.risco_geral} tone={destaque.risco_geral === "alto" ? "danger" : destaque.risco_geral === "medio" ? "warning" : "success"} />
                {destaque.tema_dominante ? (
                  <span className="metaChip">Tema: {destaque.tema_dominante}</span>
                ) : null}
                <span className="metaChip">{destaque.total_mencoes} menções</span>
              </div>
              <Link href={`/pessoas/${destaque.pessoa.id}`} className="btnPrimary highlightLink">
                Ver perfil completo <IconArrowRight />
              </Link>
            </div>
            <ScoreGauge score={destaque.score_reputacional} />
          </div>
        </section>
      ) : null}

      <section className="contentGrid">
        <article className="card">
          <div className="cardHeader">
            <div>
              <h2>Nova pessoa</h2>
              <p className="mutedText">Cadastre alguém para monitorar</p>
            </div>
          </div>
          <form onSubmit={onCreatePessoa} className="form">
            <label className="field">
              <span>Nome</span>
              <input value={nome} onChange={(e) => setNome(e.target.value)} required placeholder="Nome completo" />
            </label>
            <label className="field">
              <span>Cidade</span>
              <input value={cidade} onChange={(e) => setCidade(e.target.value)} placeholder="Ex: São Paulo" />
            </label>
            <label className="field">
              <span>Cargo</span>
              <input value={cargo} onChange={(e) => setCargo(e.target.value)} placeholder="Ex: Prefeito" />
            </label>
            <label className="field">
              <span>Palavras-chave</span>
              <input value={keywords} onChange={(e) => setKeywords(e.target.value)} placeholder="saúde, investimento" />
            </label>
            <button className="btnPrimary" type="submit">Cadastrar pessoa</button>
          </form>
        </article>

        <article className="card">
          <div className="cardHeader">
            <div>
              <h2>Pessoas monitoradas</h2>
              <p className="mutedText">{pessoas.length} perfis ativos</p>
            </div>
            <Link href="/pessoas" className="btnGhost">Ver todas</Link>
          </div>
          {pessoas.length === 0 ? (
            <div className="emptyState">Cadastre a primeira pessoa para iniciar.</div>
          ) : (
            <ul className="dataList">
              {pessoas.slice(0, 5).map((pessoa) => (
                <li key={pessoa.id} className="dataItem dataItem--clickable">
                  <Link href={`/pessoas/${pessoa.id}`} className="dataItemLink">
                    <span className="dataItemTitle">{pessoa.nome}</span>
                    <p className="dataItemMeta">
                      {pessoa.cargo || "Sem cargo"}
                      {pessoa.cidade ? ` · ${pessoa.cidade}` : ""}
                    </p>
                  </Link>
                  <div className="actionsInline">
                    <button className="btnSoft" type="button" onClick={() => onColetar(pessoa.id)}>
                      Coletar
                    </button>
                    <StatusBadge value={coletaStatus[pessoa.id] || "parado"} />
                  </div>
                </li>
              ))}
            </ul>
          )}
        </article>

        <article className="card">
          <div className="cardHeader">
            <div>
              <h2>Alertas recentes</h2>
              <p className="mutedText">Crises e eventos críticos</p>
            </div>
            <Link href="/alertas" className="btnGhost">Ver todos</Link>
          </div>
          {alertas.length === 0 ? (
            <div className="emptyState">Nenhum alerta no momento.</div>
          ) : (
            <ul className="dataList">
              {alertas.map((alerta) => (
                <li key={alerta.id} className={`dataItem${!alerta.lido ? " dataItem--alert" : ""}`}>
                  <div>
                    <span className="dataItemTitle">{alerta.titulo}</span>
                    <p className="dataItemMeta">{traduzirTipoAlerta(alerta.tipo)} · {traduzirSeveridade(alerta.severidade)}</p>
                  </div>
                  <div className="actionsInline">
                    <StatusBadge value={alerta.lido ? "lido" : "novo"} />
                    {!alerta.lido ? (
                      <button className="btnGhost" type="button" onClick={() => onMarcarAlertaLido(alerta.id)}>
                        Lido
                      </button>
                    ) : null}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </article>

        <article className="card">
          <div className="cardHeader">
            <div>
              <h2>Ranking de fontes</h2>
              <p className="mutedText">Confiabilidade dinâmica</p>
            </div>
          </div>
          {fontesRanking.length === 0 ? (
            <div className="emptyState">Sem dados de fontes ainda.</div>
          ) : (
            <ul className="dataList">
              {fontesRanking.map((fonte, index) => (
                <li key={fonte.fonte_id} className="dataItem">
                  <div className="rankingRow">
                    <span className={`rankBadge${index === 0 ? " rankBadge--top" : ""}`}>{index + 1}</span>
                    <div>
                      <span className="dataItemTitle">{fonte.nome}</span>
                      <div className="miniBar">
                        <div className="miniBarPos" style={{ width: `${fonte.mencoes_total ? (fonte.mencoes_positivas / fonte.mencoes_total) * 100 : 0}%` }} />
                        <div className="miniBarNeg" style={{ width: `${fonte.mencoes_total ? (fonte.mencoes_negativas / fonte.mencoes_total) * 100 : 0}%` }} />
                      </div>
                    </div>
                  </div>
                  <StatusBadge value={String(fonte.score_dinamico)} tone="info" />
                </li>
              ))}
            </ul>
          )}
        </article>

        <article className="card card--wide">
          <div className="cardHeader">
            <div>
              <h2>Coletas recentes</h2>
              <p className="mutedText">Situação das últimas tarefas</p>
            </div>
          </div>
          {!resumo || resumo.tarefas_recentes.length === 0 ? (
            <div className="emptyState">Nenhuma coleta executada ainda.</div>
          ) : (
            <div className="tableWrap">
              <table className="dataTable">
                <thead>
                  <tr>
                    <th>Nº</th>
                    <th>Pessoa</th>
                    <th>Situação</th>
                    <th>Novas</th>
                    <th>Encontradas</th>
                  </tr>
                </thead>
                <tbody>
                  {resumo.tarefas_recentes.map((t) => (
                    <tr key={t.id}>
                      <td>#{t.id}</td>
                      <td>{t.pessoa_id ?? "—"}</td>
                      <td><StatusBadge value={t.status} /></td>
                      <td>+{t.noticias_novas}</td>
                      <td>{t.noticias_encontradas}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </article>
      </section>
    </AppShell>
  );
}
