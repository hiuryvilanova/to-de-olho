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
import { exportRelatorioPdf, formatColetaStatus, getMencoes, getPessoa, getPessoaFontesDist, getPessoaResumo, getPessoaTemas, getPessoaTimeline, triggerColeta, getTarefa, deletePessoa, getPessoaDossie, type FonteDistribuicao, type Mencao, type Pessoa, type PessoaResumo, type TemaDistribuicao, type TimelineItem, type DossieResponse } from "@/lib/api";
import { useRequireAuth } from "@/components/AuthProvider";
import { canWrite } from "@/lib/auth";
import { formatLocalDate } from "@/lib/labels";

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
  const [dossie, setDossie] = useState<DossieResponse | null>(null);
  const [activeTab, setActiveTab] = useState("geral");

  async function carregar(sentimento = filtroSentimento, page = mencoesPage) {
    if (!user) {
      router.push("/login");
      return;
    }
    const [p, r, tl, tm, fd, mn, ds] = await Promise.all([
      getPessoa(undefined, id),
      getPessoaResumo(undefined, id),
      getPessoaTimeline(undefined, id),
      getPessoaTemas(undefined, id),
      getPessoaFontesDist(undefined, id),
      getMencoes(undefined, id, page, sentimento || undefined),
      getPessoaDossie(undefined, id).catch(() => null),
    ]);
    setPessoa(p);
    setResumo(r);
    setTimeline(tl.items);
    setTemas(tm);
    setFontes(fd);
    setMencoes(mn.items);
    setMencoesTotal(mn.total);
    setMencoesPage(page);
    setDossie(ds);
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
    setColetaStatus("coletando...");
    try {
      const payload = await triggerColeta(undefined, id);
      if (payload.status === "concluida" || payload.status === "falha") {
        setColetaStatus(
          formatColetaStatus(payload.status, payload.noticias_encontradas, payload.noticias_novas),
        );
      } else {
        for (let i = 0; i < 20; i += 1) {
          const tarefa = await getTarefa(undefined, payload.tarefa_id);
          setColetaStatus(
            formatColetaStatus(tarefa.status, tarefa.noticias_encontradas, tarefa.noticias_novas),
          );
          if (tarefa.status === "concluida" || tarefa.status === "falha") break;
          await new Promise((r) => setTimeout(r, 2000));
        }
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

      {/* Abas do Cockpit */}
      <div className="filterPills card" style={{ marginBottom: "1.5rem", padding: "0.8rem 1.2rem", display: "flex", flexWrap: "wrap", gap: "1rem" }}>
        <button
          className={`btnSoft ${activeTab === "geral" ? "active" : ""}`}
          onClick={() => setActiveTab("geral")}
          type="button"
          style={{ padding: "0.6rem 1.2rem" }}
        >
          📊 Visão Geral
        </button>
        <button
          className={`btnSoft ${activeTab === "dossie" ? "active" : ""}`}
          onClick={() => setActiveTab("dossie")}
          type="button"
          style={{ padding: "0.6rem 1.2rem" }}
        >
          📖 Dossiê & Biografia
        </button>
        {dossie?.camara && Object.keys(dossie.camara).length > 0 && (
          <button
            className={`btnSoft ${activeTab === "parlamentar" ? "active" : ""}`}
            onClick={() => setActiveTab("parlamentar")}
            type="button"
            style={{ padding: "0.6rem 1.2rem" }}
          >
            🏛️ Câmara dos Deputados
          </button>
        )}
        {dossie?.senado && Object.keys(dossie.senado).length > 0 && (
          <button
            className={`btnSoft ${activeTab === "senado" ? "active" : ""}`}
            onClick={() => setActiveTab("senado")}
            type="button"
            style={{ padding: "0.6rem 1.2rem" }}
          >
            🏛️ Senado Federal
          </button>
        )}
        <button
          className={`btnSoft ${activeTab === "compliance" ? "active" : ""}`}
          onClick={() => setActiveTab("compliance")}
          type="button"
          style={{ padding: "0.6rem 1.2rem" }}
        >
          🛡️ Compliance & Sanções
        </button>
      </div>

      {activeTab === "geral" && (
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
                        {m.noticia_data ? formatLocalDate(m.noticia_data) : ""}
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
      )}

      {activeTab === "dossie" && (
        <section className="contentGrid" style={{ gridTemplateColumns: "1fr" }}>
          <article className="card">
            <div className="cardHeader">
              <h2>Dossiê Biográfico (Wikipedia)</h2>
            </div>
            {dossie?.wikipedia?.biografia ? (
              <div style={{ display: "flex", gap: "2rem", flexDirection: "row", flexWrap: "wrap", marginTop: "1rem" }}>
                {dossie.wikipedia.imagem_url && (
                  <div 
                    style={{ 
                      width: "180px", 
                      height: "240px", 
                      borderRadius: "var(--radius-md)", 
                      backgroundSize: "cover", 
                      backgroundPosition: "center",
                      backgroundImage: `url(${dossie.wikipedia.imagem_url})`,
                      boxShadow: "0 0 15px rgba(155, 114, 203, 0.4)"
                    }} 
                  />
                )}
                <div style={{ flex: 1, minWidth: "300px" }}>
                  <p style={{ lineHeight: "1.6", fontSize: "0.95rem", color: "var(--text-primary)" }}>
                    {dossie.wikipedia.biografia}
                  </p>
                  {dossie.wikipedia.wikipedia_url && (
                    <a 
                      href={dossie.wikipedia.wikipedia_url} 
                      target="_blank" 
                      rel="noopener noreferrer" 
                      className="btnSoft" 
                      style={{ marginTop: "1.5rem", display: "inline-block" }}
                    >
                      Ver na Wikipedia original
                    </a>
                  )}
                </div>
              </div>
            ) : (
              <div className="emptyState" style={{ padding: "3rem" }}>
                <div className="emptyStateIcon">📖</div>
                <h3>Sem dossiê biográfico localizado</h3>
                <p className="mutedText">Não encontramos um artigo correspondente na Wikipedia para este monitorado.</p>
              </div>
            )}
          </article>
        </section>
      )}

      {activeTab === "parlamentar" && (
        <section className="contentGrid">
          {dossie?.camara ? (
            <>
              {/* Card de Informações Gerais */}
              <article className="card card--wide" style={{ display: "flex", gap: "1.5rem", alignItems: "center", flexWrap: "wrap" }}>
                {dossie.camara.foto_parlamentar && (
                  <img 
                    src={dossie.camara.foto_parlamentar} 
                    alt={dossie.camara.nome_parlamentar}
                    style={{ width: "90px", height: "120px", borderRadius: "var(--radius-sm)", border: "1px solid var(--border)" }}
                  />
                )}
                <div>
                  <h3 style={{ margin: 0 }}>{dossie.camara.nome_parlamentar}</h3>
                  <p className="mutedText" style={{ margin: "0.2rem 0 0.5rem" }}>
                    Deputado Federal pelo {dossie.camara.partido}-{dossie.camara.estado}
                  </p>
                  {dossie.camara.email && (
                    <span style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
                      ✉️ {dossie.camara.email}
                    </span>
                  )}
                </div>
              </article>

              {/* Card de Discursos Recentes com Sentimento */}
              <article className="card card--wide">
                <div className="cardHeader">
                  <h2>Discursos Recentes no Plenário</h2>
                  <p className="mutedText">Monitoramento de pronunciamentos analisados por IA</p>
                </div>
                {dossie.camara.discursos && Array.isArray(dossie.camara.discursos) && dossie.camara.discursos.length > 0 ? (
                  <ul className="mentionFeed" style={{ marginTop: "1rem" }}>
                    {dossie.camara.discursos.map((d, index) => (
                      <li key={index} className="mentionItem">
                        <div className="mentionItemHeader" style={{ marginBottom: "0.4rem" }}>
                          <StatusBadge 
                            value={d.sentimento} 
                            tone={d.sentimento === "positivo" ? "success" : d.sentimento === "negativo" ? "danger" : "neutral"} 
                          />
                          <span className="mentionDate">📅 {d.data ? formatLocalDate(d.data) : ""}</span>
                        </div>
                        <strong style={{ display: "block", fontSize: "0.92rem", color: "var(--text-primary)" }}>{d.sumario}</strong>
                        <blockquote style={{ fontSize: "0.85rem", fontStyle: "italic", margin: "0.5rem 0", color: "var(--text-muted)", borderLeft: "2px solid var(--border)", paddingLeft: "0.6rem" }}>
                          "{d.transcricao}"
                        </blockquote>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <div className="chartEmpty">Nenhum discurso parlamentar recente localizado</div>
                )}
              </article>

              {/* Card de Projetos de Lei e Proposições */}
              <article className="card">
                <div className="cardHeader">
                  <h2>Proposições & Leis de Autoria</h2>
                </div>
                {dossie.camara.proposicoes && dossie.camara.proposicoes.length > 0 ? (
                  <ul className="dataList" style={{ marginTop: "1rem" }}>
                    {dossie.camara.proposicoes.map((p, index) => (
                      <li key={index} className="dataItem" style={{ flexDirection: "column", alignItems: "flex-start", gap: "0.3rem" }}>
                        <div style={{ display: "flex", gap: "0.4rem", alignItems: "center" }}>
                          <span className="metaChip" style={{ fontSize: "0.75rem" }}>{p.tipo} {p.numero}/{p.ano}</span>
                        </div>
                        <p style={{ fontSize: "0.85rem", margin: 0, color: "var(--text-primary)", fontWeight: 500 }}>
                          {p.ementa.substring(0, 180)}{(p.ementa.length > 180) ? "..." : ""}
                        </p>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <div className="chartEmpty">Nenhuma proposição parlamentar recente localizada</div>
                )}
              </article>

              {/* Card de Gastos de Gabinete */}
              <article className="card">
                <div className="cardHeader">
                  <h2>Gastos de Gabinete Recentes</h2>
                </div>
                {dossie.camara.despesas && dossie.camara.despesas.length > 0 ? (
                  <ul className="dataList" style={{ marginTop: "1rem" }}>
                    {dossie.camara.despesas.map((dp, index) => (
                      <li key={index} className="dataItem" style={{ padding: "0.6rem 0" }}>
                        <div style={{ flex: 1, minWidth: 0 }}>
                          <span className="dataItemTitle" style={{ fontSize: "0.82rem", display: "block", textOverflow: "ellipsis", overflow: "hidden", whiteSpace: "nowrap" }}>
                            {dp.tipo}
                          </span>
                        </div>
                        <span style={{ fontSize: "0.85rem", fontWeight: 600, color: "var(--text-primary)" }}>
                          R$ {dp.valor.toLocaleString("pt-BR", { minimumFractionDigits: 2 })}
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <div className="chartEmpty">Nenhuma despesa recente registrada</div>
                )}
              </article>
            </>
          ) : (
            <div className="emptyState card card--wide">
              <h3>Painel Parlamentar Indisponível</h3>
              <p className="mutedText">Apenas monitorados cadastrados como Deputado/Senador possuem conexão aos Dados Abertos.</p>
            </div>
          )}
        </section>
      )}

      {activeTab === "senado" && (
        <section className="contentGrid" style={{ gridTemplateColumns: "1fr" }}>
          <article className="card">
            <div className="cardHeader">
              <h2>Dados do Senado Federal</h2>
            </div>
            {dossie?.senado && Object.keys(dossie.senado).length > 0 ? (
              <div style={{ marginTop: "1.5rem", display: "flex", flexDirection: "column", gap: "1.5rem" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "1.5rem", padding: "1rem", borderRadius: "var(--radius-md)", background: "rgba(59, 130, 246, 0.06)", border: "1px solid rgba(59, 130, 246, 0.2)" }}>
                  {dossie.senado.foto_parlamentar && (
                    <img 
                      src={dossie.senado.foto_parlamentar} 
                      alt={dossie.senado.nome_parlamentar}
                      style={{ width: "80px", height: "100px", objectFit: "cover", borderRadius: "var(--radius-sm)" }}
                    />
                  )}
                  <div>
                    <h3 style={{ margin: 0 }}>{dossie.senado.nome_parlamentar}</h3>
                    <p style={{ margin: "0.2rem 0 0", color: "var(--text-muted)" }}>
                      Senador(a) pelo {dossie.senado.partido}-{dossie.senado.estado}
                    </p>
                    {dossie.senado.email && (
                      <p style={{ margin: "0.2rem 0 0", fontSize: "0.85rem", color: "var(--text-muted)" }}>
                        ✉️ {dossie.senado.email}
                      </p>
                    )}
                  </div>
                </div>

                {/* Comissões */}
                {dossie.senado.comissoes && dossie.senado.comissoes.length > 0 && (
                  <div style={{ marginTop: "1rem" }}>
                    <h3 style={{ marginBottom: "1rem" }}>Comissões</h3>
                    <ul className="dataList">
                      {dossie.senado.comissoes.map((c, index) => (
                        <li key={index} className="dataItem" style={{ justifyContent: "space-between" }}>
                          <div>
                            <strong>{c.sigla}</strong>
                            <span style={{ marginLeft: "0.6rem", color: "var(--text-muted)", fontSize: "0.88rem" }}>{c.nome}</span>
                          </div>
                          <span className="metaChip">{c.cargo}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Matérias de Autoria */}
                {dossie.senado.materias && dossie.senado.materias.length > 0 && (
                  <div style={{ marginTop: "1rem" }}>
                    <h3 style={{ marginBottom: "1rem" }}>Matérias de Autoria</h3>
                    <ul className="dataList">
                      {dossie.senado.materias.map((m, index) => (
                        <li key={index} className="dataItem" style={{ flexDirection: "column", alignItems: "flex-start", gap: "0.4rem", padding: "1rem", border: "1px solid var(--border)", borderRadius: "var(--radius-sm)", marginBottom: "0.5rem" }}>
                          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                            <span className="metaChip" style={{ background: "rgba(59, 130, 246, 0.12)", color: "#3b82f6" }}>
                              {m.tipo} {m.numero}/{m.ano}
                            </span>
                          </div>
                          <p style={{ margin: 0, fontSize: "0.88rem", color: "var(--text-primary)" }}>{m.ementa}</p>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ) : (
              <div className="emptyState card card--wide">
                <h3>Dados do Senado Indisponíveis</h3>
                <p className="mutedText">Nenhum dado disponível do Senado Federal para este monitorado.</p>
              </div>
            )}
          </article>
        </section>
      )}

      {activeTab === "compliance" && (
        <section className="contentGrid" style={{ gridTemplateColumns: "1fr" }}>
          <article className="card">
            <div className="cardHeader">
              <h2>Situação de Compliance Governamental (CGU / CEIS / CNEP)</h2>
            </div>
            
            <div style={{ marginTop: "1.5rem", display: "flex", flexDirection: "column", gap: "1.5rem" }}>
              <div 
                style={{ 
                  display: "flex", 
                  alignItems: "center", 
                  gap: "1.5rem", 
                  padding: "1.2rem", 
                  borderRadius: "var(--radius-md)", 
                  background: dossie?.cgu_compliance?.ficha_limpa ? "rgba(16, 185, 129, 0.08)" : "rgba(239, 68, 68, 0.08)",
                  border: `1px solid ${dossie?.cgu_compliance?.ficha_limpa ? "#10b981" : "#ef4444"}`
                }}
              >
                <div style={{ fontSize: "2.5rem" }}>
                  {dossie?.cgu_compliance?.ficha_limpa ? "🛡️" : "⚠️"}
                </div>
                <div>
                  <h3 style={{ margin: 0, color: dossie?.cgu_compliance?.ficha_limpa ? "#10b981" : "#ef4444" }}>
                    {dossie?.cgu_compliance?.ficha_limpa ? "Status Regular (Ficha Limpa)" : "Restrição Reputacional Encontrada"}
                  </h3>
                  <p style={{ margin: "0.2rem 0 0", fontSize: "0.9rem", color: "var(--text-primary)" }}>
                    {dossie?.cgu_compliance?.mensagem}
                  </p>
                  {dossie?.cgu_compliance?.fonte && (
                    <p style={{ margin: "0.3rem 0 0", fontSize: "0.78rem", color: "var(--text-muted)" }}>
                      Fonte: {dossie.cgu_compliance.fonte}
                    </p>
                  )}
                </div>
              </div>

              {dossie?.cgu_compliance?.ceis && dossie.cgu_compliance.ceis.length > 0 && (
                <div style={{ marginTop: "1rem" }}>
                  <h3 style={{ marginBottom: "1rem" }}>Ocorrências no CEIS (Sanções Administrativas)</h3>
                  <ul className="dataList">
                    {dossie.cgu_compliance.ceis.map((c, index) => (
                      <li key={index} className="dataItem" style={{ flexDirection: "column", alignItems: "flex-start", gap: "0.4rem", padding: "1rem", border: "1px solid var(--border)", borderRadius: "var(--radius-sm)", marginBottom: "0.5rem" }}>
                        <div style={{ display: "flex", justifyContent: "space-between", width: "100%" }}>
                          <strong>{c.orgao_sancionador}</strong>
                          <span className="metaChip" style={{ background: "rgba(239, 68, 68, 0.1)", color: "#ef4444" }}>Sanção</span>
                        </div>
                        <p style={{ margin: 0, fontSize: "0.88rem", color: "var(--text-primary)" }}>
                          {c.tipo_sancao}
                        </p>
                        {c.fundamentacao && (
                          <p style={{ margin: 0, fontSize: "0.82rem", color: "var(--text-muted)" }}>
                            Fundamentação: {c.fundamentacao}
                          </p>
                        )}
                        <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "0.2rem" }}>
                          Vigência: {formatLocalDate(c.data_inicio)} até {formatLocalDate(c.data_fim)}
                        </div>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {dossie?.cgu_compliance?.cnep && dossie.cgu_compliance.cnep.length > 0 && (
                <div style={{ marginTop: "1rem" }}>
                  <h3 style={{ marginBottom: "1rem" }}>Ocorrências no CNEP (Empresas Punidas)</h3>
                  <ul className="dataList">
                    {dossie.cgu_compliance.cnep.map((c, index) => (
                      <li key={index} className="dataItem" style={{ flexDirection: "column", alignItems: "flex-start", gap: "0.4rem", padding: "1rem", border: "1px solid var(--border)", borderRadius: "var(--radius-sm)", marginBottom: "0.5rem" }}>
                        <div style={{ display: "flex", justifyContent: "space-between", width: "100%" }}>
                          <strong>{c.orgao_sancionador}</strong>
                          <span className="metaChip" style={{ background: "rgba(245, 158, 11, 0.1)", color: "#f59e0b" }}>Punição</span>
                        </div>
                        <p style={{ margin: 0, fontSize: "0.88rem", color: "var(--text-primary)" }}>{c.tipo_sancao}</p>
                        <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "0.2rem" }}>
                          Vigência: {formatLocalDate(c.data_inicio)} até {formatLocalDate(c.data_fim)}
                        </div>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Dados Eleitorais TSE */}
              {dossie?.tse && Object.keys(dossie.tse).length > 0 && (
                <div style={{ marginTop: "1.5rem" }}>
                  <h3 style={{ marginBottom: "1rem" }}>📋 Dados Eleitorais (TSE)</h3>
                  <div style={{ padding: "1rem", borderRadius: "var(--radius-md)", background: "rgba(99, 102, 241, 0.06)", border: "1px solid rgba(99, 102, 241, 0.2)" }}>
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))", gap: "0.8rem" }}>
                      {dossie.tse.nome_urna && (
                        <div><strong style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>Nome de Urna</strong><p style={{ margin: 0 }}>{dossie.tse.nome_urna}</p></div>
                      )}
                      {dossie.tse.numero_candidato && (
                        <div><strong style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>Número</strong><p style={{ margin: 0 }}>{dossie.tse.numero_candidato}</p></div>
                      )}
                      {dossie.tse.cargo && (
                        <div><strong style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>Cargo Pleiteado</strong><p style={{ margin: 0 }}>{dossie.tse.cargo}</p></div>
                      )}
                      {dossie.tse.partido && (
                        <div><strong style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>Partido</strong><p style={{ margin: 0 }}>{dossie.tse.partido}</p></div>
                      )}
                      {dossie.tse.situacao && (
                        <div><strong style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>Situação</strong><p style={{ margin: 0 }}>{dossie.tse.situacao}</p></div>
                      )}
                      {dossie.tse.uf && (
                        <div><strong style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>UF</strong><p style={{ margin: 0 }}>{dossie.tse.uf}</p></div>
                      )}
                      {dossie.tse.municipio && (
                        <div><strong style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>Município</strong><p style={{ margin: 0 }}>{dossie.tse.municipio}</p></div>
                      )}
                      {dossie.tse.eleicao && (
                        <div><strong style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>Eleição</strong><p style={{ margin: 0 }}>{dossie.tse.eleicao}</p></div>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </div>
          </article>
        </section>
      )}
    </AppShell>
  );
}
