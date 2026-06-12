"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { AppShell } from "@/components/AppShell";
import { useRequireAuth } from "@/components/AuthProvider";
import { IconSearch } from "@/components/Icons";
import { DashboardSkeleton } from "@/components/Skeleton";
import { StatusBadge } from "@/components/StatusBadge";
import { listNoticias, type Noticia } from "@/lib/api";

export default function NoticiasPage() {
  const router = useRouter();
  const { user, loading: authLoading } = useRequireAuth();
  const [loading, setLoading] = useState(true);
  const [noticias, setNoticias] = useState<Noticia[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");

  useEffect(() => {
    if (authLoading || !user) return;
    setLoading(true);
    listNoticias(undefined, 1, search)
      .then((data) => {
        setNoticias(data.items);
        setTotal(data.total);
      })
      .finally(() => setLoading(false));
  }, [user, authLoading, search]);

  if (authLoading || loading) {
    return (
      <AppShell title="Notícias" onLogout={() => router.push("/login")}>
        <DashboardSkeleton />
      </AppShell>
    );
  }

  return (
    <AppShell
      title="Notícias coletadas"
      subtitle={`${total} artigos indexados`}
      badge="Notícias"
      onLogout={() => router.push("/login")}
    >
      <div className="searchBar">
        <IconSearch />
        <input
          type="search"
          placeholder="Buscar notícias..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {noticias.length === 0 ? (
        <div className="emptyState card" style={{ padding: "3rem" }}>
          Nenhuma notícia coletada ainda. Dispare uma coleta no dashboard.
        </div>
      ) : (
        <div className="newsGrid">
          {noticias.map((noticia) => (
            <article key={noticia.id} className="card newsCard">
              {noticia.imagem_url ? (
                <div
                  className="newsCardImage"
                  style={{ backgroundImage: `url(${noticia.imagem_url})` }}
                />
              ) : (
                <div className="newsCardImage newsCardImage--placeholder" />
              )}
              <div className="newsCardBody">
                <div className="newsCardMeta">
                  <StatusBadge value={noticia.fonte_nome || "Fonte"} tone="info" />
                  {noticia.fonte_confiabilidade ? (
                    <span className="metaChip">{noticia.fonte_confiabilidade}</span>
                  ) : null}
                </div>
                <h3>{noticia.titulo}</h3>
                {noticia.resumo ? <p className="mutedText newsExcerpt">{noticia.resumo}</p> : null}
                <div className="newsCardFooter">
                  <span className="dataItemMeta">
                    {noticia.data_publicacao
                      ? new Date(noticia.data_publicacao).toLocaleDateString("pt-BR")
                      : "Data desconhecida"}
                  </span>
                  <a
                    href={noticia.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btnSoft"
                  >
                    Ler original
                  </a>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </AppShell>
  );
}
