"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";

import { AppShell } from "@/components/AppShell";
import { ScoreGauge } from "@/components/charts/ScoreGauge";
import { SentimentDonut } from "@/components/charts/SentimentDonut";
import { ThemeChart } from "@/components/charts/ThemeChart";
import { TimelineChart } from "@/components/charts/TimelineChart";
import { DashboardSkeleton } from "@/components/Skeleton";
import { StatusBadge } from "@/components/StatusBadge";
import { exportRelatorioPdf, getMencoes, getPessoa, getPessoaFontesDist, getPessoaResumo, getPessoaTemas, getPessoaTimeline, triggerColeta, getTarefa, deletePessoa, type FonteDistribuicao, type Mencao, type Pessoa, type PessoaResumo, type TemaDistribuicao, type TimelineItem } from "@/lib/api";
import { useRequireAuth } from "@/components/AuthProvider";
import { canWrite } from "@/lib/auth";

export default function PessoaDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { user } = useRequireAuth();
  const id = Number(params.id);

  const [loading, setLoading] = useState(true);
  const [pessoa, setPessoa] = useState<Pessoa | null>(null);
  const [resumo, setResumo] = useState<PessoaResumo | null>(null);
  const [timeline, setTimeline] = useState<TimelineItem[]>([]);
  const [temas, setTemas] = useState<TemaDistribuicao[]>([]);
  const [fontes, setFontes] = useState<FonteDistribuicao[]>([]);
  const [mencoes, setMencoes] = useState<Mencao[]>([]);
  const [mencoesPage, setMencoesPage] = useState(1);
  const [mencoesTotal, setMencoesTotal] = useState(0);
  const [coletaStatus, setColetaStatus] = useState("parado");
  const [filtroSentimento, setFiltroSentimento] = useState("");

  async function carregar(sentimento = filtroSentimento, page = mencoesPage) {
    if (!user) {
      router.push("/login");
      return;
    }
    const [p, r, tl, tm, fd, mn] = await Promise.all([
      getPessoa(undefined, id),
      getPessoaResumo(undefined, id),
      getPessoaTimeline(undefined, id),
      getPessoaTemas(undefined, id),
      getPessoaFontesDist(undefined, id),
      getMencoes(undefined, id, page, sentimento || undefined),
    ]);
    setPessoa(p);
    setResumo(r);
    setTimeline(tl.items);
    setTemas(tm);
    setFontes(fd);
    setMencoes(mn.items);
    setMencoesTotal(mn.total);
    setMencoesPage(page);
  }

  useEffect(() => {
    if (!id || Number.isNaN(id)) return;
    carregar()
      .catch(() => router.push("/pessoas"))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  async function onColetar() {
    if (!user) return;
    setColetaStatus("enfileirando...");
    try {
      const payload = await triggerColeta(undefined, id);
      for (let i = 0; i < 20; i += 1) {
        const tarefa = await getTarefa(undefined, payload.tarefa_id);
        setColetaStatus(tarefa.status);
        if (tarefa.status === "concluida" || tarefa.status === "falha") break;
        await new Promise((r) => setTimeout(r, 2000));
      }
      await carregar();
    } catch {
      setColetaStatus("falha");
    }
  }

  if (loading || !pessoa || !resumo) {
    return (
      <AppShell title="Perfil" onLogout={() => router.push("/login")}>
        <DashboardSkeleton />
      </AppShell>
    );
  }

  return (
    <AppShell
      title={pessoa.nome}
      subtitle={[pessoa.cargo, pessoa.cidade].filter(Boolean).join(" · ") || "Perfil monitorado"}
      badge="Perfil"
      onLogout={() => router.push("/login")}
      headerActions={
        <>
          <StatusBadge value={resumo.risco_geral} tone={resumo.risco_geral === "alto" ? "danger" : resumo.risco_geral === "medio" ? "warning" : "success"} />
          <button className="btnGhost" type="button" onClick={async () => {
            const blob = await exportRelatorioPdf(undefined, id);
            const url = URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = url;
            a.download = `relatorio-${id}.pdf`;
            a.click();
          }}>Exportar PDF</button>
          {canWrite(user) ? (
            <>
              <button className="btnPrimary" type="button" onClick={onColetar}>Coletar agora</button>
              <button className="btnGhost" type="button" onClick={async () => {
                if (!confirm("Excluir esta pessoa?")) return;
                await deletePessoa(undefined, id);
                router.push("/pessoas");
              }}>Excluir</button>
            </>
          ) : null}
          <StatusBadge value={coletaStatus} />
        </>
      }
    >
      <section className="profileHero card">
        <ScoreGauge score={resumo.score_reputacional} size={160} />
        <div className="profileHeroStats">
          <div className="profileStat">
            <strong>{resumo.total_mencoes}</strong>
            <span>Menções</span>
          </div>
          <div className="profileStat">
            <strong>{resumo.mencoes_positivas}</strong>
            <span>Positivas</span>
          </div>
          <div className="profileStat">
            <strong>{resumo.mencoes_negativas}</strong>
            <span>Negativas</span>
          </div>
          <div className="profileStat">
            <strong>{resumo.tema_dominante || "—"}</strong>
            <span>Tema dominante</span>
          </div>
          <div className="profileStat">
            <strong>{resumo.fonte_mais_frequente || "—"}</strong>
            <span>Fonte principal</span>
          </div>
        </div>
        {pessoa.palavras_chave.length > 0 ? (
          <div className="keywordTags">
            {pessoa.palavras_chave.map((k) => (
              <span key={k} className="keywordTag">{k}</span>
            ))}
          </div>
        ) : null}
      </section>

      <section className="contentGrid">
        <article className="card card--wide">
          <div className="cardHeader"><h2>Evolução temporal</h2></div>
          <TimelineChart items={timeline} />
        </article>

        <article className="card">
          <div className="cardHeader"><h2>Sentimento</h2></div>
          <SentimentDonut
            positivas={resumo.mencoes_positivas}
            negativas={resumo.mencoes_negativas}
            neutras={resumo.mencoes_neutras}
            mistas={resumo.mencoes_mistas}
          />
        </article>

        <article className="card">
          <div className="cardHeader"><h2>Temas</h2></div>
          <ThemeChart items={temas} />
        </article>

        <article className="card">
          <div className="cardHeader"><h2>Fontes</h2></div>
          {fontes.length === 0 ? (
            <div className="chartEmpty">Sem distribuição de fontes</div>
          ) : (
            <ul className="dataList">
              {fontes.slice(0, 8).map((f) => (
                <li key={f.fonte} className="dataItem">
                  <div>
                    <span className="dataItemTitle">{f.fonte}</span>
                    <p className="dataItemMeta">{f.confiabilidade}</p>
                  </div>
                  <StatusBadge value={String(f.count)} tone="info" />
                </li>
              ))}
            </ul>
          )}
        </article>

        <article className="card card--wide">
          <div className="cardHeader">
            <div>
              <h2>Menções recentes</h2>
              <p className="mutedText">Feed analisado por IA</p>
            </div>
            <div className="filterPills">
              {["", "positivo", "negativo", "neutro"].map((s) => (
                <button
                  key={s || "all"}
                  className={`btnSoft${filtroSentimento === s ? " active" : ""}`}
                  type="button"
                  onClick={() => {
                    setFiltroSentimento(s);
                    carregar(s);
                  }}
                >
                  {s || "Todos"}
                </button>
              ))}
            </div>
          </div>
          {mencoes.length === 0 ? (
            <div className="emptyState">Nenhuma menção encontrada.</div>
          ) : (
            <ul className="mentionFeed">
              {mencoes.map((m) => (
                <li key={m.id} className="mentionItem">
                  <div className="mentionItemHeader">
                    <StatusBadge value={m.sentimento} />
                    {m.risco ? <StatusBadge value={m.risco} tone="danger" /> : null}
                    <span className="mentionDate">
                      {m.noticia_data ? new Date(m.noticia_data).toLocaleDateString("pt-BR") : ""}
                    </span>
                  </div>
                  <strong>{m.noticia_titulo || "Sem título"}</strong>
                  {m.trecho_relevante ? <p className="mentionExcerpt">{m.trecho_relevante}</p> : null}
                  <div className="mentionFooter">
                    <span>{m.fonte_nome || "Fonte desconhecida"}</span>
                    {m.tema_principal ? <span className="metaChip">{m.tema_principal}</span> : null}
                    {m.noticia_url ? (
                      <a href={m.noticia_url} target="_blank" rel="noopener noreferrer" className="mentionLink">
                        Abrir notícia
                      </a>
                    ) : null}
                  </div>
                </li>
              ))}
            </ul>
          )}
          {mencoesTotal > 20 ? (
            <div className="filterPills" style={{ marginTop: "1rem" }}>
              <button className="btnGhost" type="button" disabled={mencoesPage <= 1} onClick={() => carregar(filtroSentimento, mencoesPage - 1)}>Anterior</button>
              <span className="mutedText">Página {mencoesPage} · {mencoesTotal} total</span>
              <button className="btnGhost" type="button" disabled={mencoesPage * 20 >= mencoesTotal} onClick={() => carregar(filtroSentimento, mencoesPage + 1)}>Próxima</button>
            </div>
          ) : null}
        </article>
      </section>
    </AppShell>
  );
}
