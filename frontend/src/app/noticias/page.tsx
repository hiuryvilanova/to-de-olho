"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { AppShell } from "@/components/AppShell";
import { useRequireAuth } from "@/components/AuthProvider";
import { IconSearch } from "@/components/Icons";
import { DashboardSkeleton } from "@/components/Skeleton";
import { StatusBadge } from "@/components/StatusBadge";
import { listNoticias, type Noticia } from "@/lib/api";
import { formatLocalDate } from "@/lib/labels";

export default function NoticiasPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useRequireAuth();
  const [loading, setLoading] = useState(true);
  const [noticias, setNoticias] = useState<Noticia[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [sentimento, setSentimento] = useState("");
  const [risco, setRisco] = useState("");
  const [sortBy, setSortBy] = useState("data_publicacao:desc");
  const [page, setPage] = useState(1);

  const highlightText = (text: string | null | undefined, query: string) => {
    if (!text) return "";
    if (!query || !query.trim()) return text;
    const escapedQuery = query.replace(/[-\/\\^$*+?.()|[\]{}]/g, "\\$&");
    const regex = new RegExp(`(${escapedQuery})`, "gi");
    const parts = text.split(regex);
    return (
      <>
        {parts.map((part, index) => 
          regex.test(part) ? (
            <mark key={index} style={{ background: "rgba(245, 158, 11, 0.35)", color: "inherit", borderRadius: "2px", padding: "0 2px" }}>
              {part}
            </mark>
          ) : (
            part
          )
        )}
      </>
    );
  };

  useEffect(() => {
    if (authLoading || !user) return;
    setLoading(true);
    listNoticias(
      undefined,
      page,
      search,
      sentimento || undefined,
      risco || undefined,
      sortBy
    )
      .then((data) => {
        setNoticias(data.items);
        setTotal(data.total);
      })
      .catch((err) => {
        console.error(err);
      })
      .finally(() => setLoading(false));
  }, [user, authLoading, page, search, sentimento, risco, sortBy]);

  // Resetar página quando filtros mudam
  const handleSearchChange = (val: string) => {
    setSearch(val);
    setPage(1);
  };

  const handleSentimentoChange = (val: string) => {
    setSentimento(sentimento === val ? "" : val);
    setPage(1);
  };

  const handleRiscoChange = (val: string) => {
    setRisco(risco === val ? "" : val);
    setPage(1);
  };

  const handleSortChange = (val: string) => {
    setSortBy(val);
    setPage(1);
  };

  const handleClearFilters = () => {
    setSearch("");
    setSentimento("");
    setRisco("");
    setSortBy("data_publicacao:desc");
    setPage(1);
  };

  if (authLoading) {
    return (
      <AppShell title="Notícias" onLogout={() => router.push("/login")}>
        <DashboardSkeleton />
      </AppShell>
    );
  }

  const sentimentos = [
    { value: "positivo", label: "Positivo" },
    { value: "neutro", label: "Neutro" },
    { value: "negativo", label: "Negativo" },
    { value: "misto", label: "Misto" },
  ];

  const riscos = [
    { value: "baixo", label: "Baixo" },
    { value: "medio", label: "Médio" },
    { value: "alto", label: "Alto" },
  ];

  return (
    <AppShell
      title="Notícias coletadas"
      subtitle={`${total} artigos indexados no sistema`}
      badge="Notícias"
      onLogout={() => router.push("/login")}
    >
      {/* Painel de Filtros Premium */}
      <div className="card highlightCard" style={{ marginBottom: "1.5rem" }}>
        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          
          {/* Barra de Busca e Ordenação */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr auto auto", gap: "1rem", alignItems: "center" }}>
            <div className="searchBar" style={{ margin: 0 }}>
              <IconSearch />
              <input
                type="search"
                placeholder="Buscar por palavras-chave no título, resumo ou conteúdo..."
                value={search}
                onChange={(e) => handleSearchChange(e.target.value)}
              />
            </div>

            <div className="field" style={{ gap: 0 }}>
              <select
                value={sortBy}
                onChange={(e) => handleSortChange(e.target.value)}
                style={{
                  background: "rgba(7, 11, 20, 0.8)",
                  color: "var(--text-primary)",
                  border: "1px solid var(--border-strong)",
                  borderRadius: "var(--radius-sm)",
                  padding: "0.72rem 1rem",
                  cursor: "pointer",
                  outline: "none"
                }}
              >
                <option value="data_publicacao:desc">Mais recentes</option>
                <option value="data_publicacao:asc">Mais antigas</option>
              </select>
            </div>

            {(search || sentimento || risco || sortBy !== "data_publicacao:desc") && (
              <button className="btnGhost" onClick={handleClearFilters} style={{ padding: "0.72rem 1rem" }}>
                Limpar filtros
              </button>
            )}
          </div>

          {/* Filtros de Sentimento e Risco */}
          <div style={{ display: "flex", flexWrap: "wrap", gap: "2.5rem", borderTop: "1px solid var(--border)", paddingTop: "1rem" }}>
            
            {/* Sentimento Pills */}
            <div style={{ display: "flex", flexDirection: "column", gap: "0.4rem" }}>
              <span style={{ fontSize: "0.8rem", color: "var(--text-muted)", fontWeight: 600, textTransform: "uppercase" }}>Sentimento</span>
              <div className="filterPills">
                {sentimentos.map((s) => (
                  <button
                    key={s.value}
                    type="button"
                    className={`btnSoft ${sentimento === s.value ? "active" : ""}`}
                    onClick={() => handleSentimentoChange(s.value)}
                    style={{ fontSize: "0.8rem", padding: "0.4rem 0.8rem" }}
                  >
                    {s.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Risco Pills */}
            <div style={{ display: "flex", flexDirection: "column", gap: "0.4rem" }}>
              <span style={{ fontSize: "0.8rem", color: "var(--text-muted)", fontWeight: 600, textTransform: "uppercase" }}>Risco</span>
              <div className="filterPills">
                {riscos.map((r) => (
                  <button
                    key={r.value}
                    type="button"
                    className={`btnSoft ${risco === r.value ? "active" : ""}`}
                    onClick={() => handleRiscoChange(r.value)}
                    style={{ fontSize: "0.8rem", padding: "0.4rem 0.8rem" }}
                  >
                    {r.label}
                  </button>
                ))}
              </div>
            </div>

          </div>

        </div>
      </div>

      {loading ? (
        <DashboardSkeleton />
      ) : noticias.length === 0 ? (
        <div className="emptyState card" style={{ padding: "4rem 2rem" }}>
          <div className="emptyStateIcon">🔍</div>
          <h3>Nenhuma notícia encontrada</h3>
          <p className="mutedText" style={{ marginTop: "0.5rem" }}>
            Não encontramos resultados para os filtros selecionados. Tente ajustar os termos de busca ou limpar os filtros.
          </p>
          <button className="btnPrimary" onClick={handleClearFilters} style={{ marginTop: "1.5rem" }}>
            Limpar Filtros e Ver Tudo
          </button>
        </div>
      ) : (
        <>
          <div className="newsGrid">
            {noticias.map((noticia) => {
              const isAlert = noticia.sentimento === "negativo" || noticia.risco === "alto";
              return (
                <article
                  key={noticia.id}
                  className={`card newsCard ${isAlert ? "dataItem--alert" : ""}`}
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    justifyContent: "space-between",
                    transition: "all 0.2s ease-in-out",
                  }}
                >
                  <div>
                    {noticia.imagem_url ? (
                      <div
                        className="newsCardImage"
                        style={{ backgroundImage: `url(${noticia.imagem_url})` }}
                      />
                    ) : (
                      <div className="newsCardImage newsCardImage--placeholder" />
                    )}
                    <div className="newsCardBody">
                      <div className="newsCardMeta" style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem", alignItems: "center" }}>
                        <StatusBadge value={noticia.fonte_nome || "Mídia"} tone="info" />
                        {noticia.sentimento && (
                          <StatusBadge
                            value={noticia.sentimento}
                            tone={
                              noticia.sentimento === "positivo"
                                ? "success"
                                : noticia.sentimento === "negativo"
                                ? "danger"
                                : noticia.sentimento === "neutro"
                                ? "neutral"
                                : "warning"
                            }
                          />
                        )}
                        {noticia.risco && (
                          <StatusBadge
                            value={`Risco ${noticia.risco}`}
                            tone={noticia.risco === "alto" ? "danger" : noticia.risco === "medio" ? "warning" : "success"}
                          />
                        )}
                        {noticia.tema_principal && (
                          <StatusBadge
                            value={`📚 ${noticia.tema_principal}`}
                            tone="neutral"
                          />
                        )}
                      </div>
                      <h3 style={{ marginTop: "0.5rem" }}>{highlightText(noticia.titulo, search)}</h3>
                      {noticia.resumo ? (
                        <p className="mutedText newsExcerpt" style={{ fontSize: "0.85rem", margin: "0.5rem 0 0" }}>
                          {highlightText(noticia.resumo, search)}
                        </p>
                      ) : null}
                      {noticia.trecho_relevante && (
                        <blockquote
                          style={{
                            marginTop: "1rem",
                            paddingLeft: "0.8rem",
                            borderLeft: "3px solid var(--neon-purple, #9b72cb)",
                            fontStyle: "italic",
                            fontSize: "0.82rem",
                            color: "var(--text-muted, #94a3b8)",
                            lineHeight: "1.4",
                            background: "rgba(155, 114, 203, 0.05)",
                            paddingTop: "0.3rem",
                            paddingBottom: "0.3rem",
                            paddingRight: "0.5rem",
                            borderRadius: "0 var(--radius-sm) var(--radius-sm) 0"
                          }}
                        >
                          "{highlightText(noticia.trecho_relevante, search)}"
                        </blockquote>
                      )}
                    </div>
                  </div>
                  
                  <div className="newsCardBody" style={{ paddingTop: 0 }}>
                    <div className="newsCardFooter" style={{ borderTop: "1px solid var(--border)", paddingTop: "0.75rem", marginTop: "1rem" }}>
                      <span className="dataItemMeta" style={{ fontSize: "0.8rem" }}>
                        📅 {noticia.data_publicacao ? formatLocalDate(noticia.data_publicacao) : "Data desconhecida"}
                      </span>
                      <a
                        href={noticia.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="btnSoft"
                        style={{ fontSize: "0.8rem", padding: "0.4rem 0.8rem" }}
                      >
                        Ler original
                      </a>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>

          {/* Paginação Premium */}
          {total > 20 && (
            <div style={{ display: "flex", justifyContent: "center", alignItems: "center", gap: "1.5rem", marginTop: "2rem" }}>
              <button
                className="btnGhost"
                type="button"
                disabled={page <= 1}
                onClick={() => setPage(page - 1)}
                style={{ padding: "0.5rem 1rem" }}
              >
                ← Anterior
              </button>
              <span className="mutedText" style={{ fontSize: "0.9rem" }}>
                Página <strong>{page}</strong> de <strong>{Math.ceil(total / 20)}</strong> ({total} total)
              </span>
              <button
                className="btnGhost"
                type="button"
                disabled={page * 20 >= total}
                onClick={() => setPage(page + 1)}
                style={{ padding: "0.5rem 1rem" }}
              >
                Próxima →
              </button>
            </div>
          )}
        </>
      )}
    </AppShell>
  );
}
