"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

import { AppShell } from "@/components/AppShell";
import { useRequireAuth } from "@/components/AuthProvider";
import { backfillMeilisearch, updateMe } from "@/lib/api";
import { traduzirPapel } from "@/lib/labels";
import { setAuth } from "@/lib/auth";

export default function ConfiguracoesPage() {
  const router = useRouter();
  const { user, refresh } = useRequireAuth();
  const [nome, setNome] = useState(user?.nome ?? "");
  const [email, setEmail] = useState(user?.email ?? "");
  const [senhaAtual, setSenhaAtual] = useState("");
  const [senhaNova, setSenhaNova] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [backfillLoading, setBackfillLoading] = useState(false);
  const [backfillMsg, setBackfillMsg] = useState<string | null>(null);

  async function onBackfill() {
    setBackfillLoading(true);
    setBackfillMsg(null);
    try {
      const res = await backfillMeilisearch();
      setBackfillMsg(`${res.message} — ${res.indexed} notícias indexadas.`);
    } catch (err) {
      setBackfillMsg(err instanceof Error ? err.message : "Erro na reindexação");
    } finally {
      setBackfillLoading(false);
    }
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setErro(null);
    setMsg(null);
    try {
      const updated = await updateMe(undefined, {
        nome,
        email,
        senha_atual: senhaNova ? senhaAtual : undefined,
        senha_nova: senhaNova || undefined,
      });
      setAuth(null, updated);
      await refresh();
      setMsg("Perfil atualizado com sucesso.");
      setSenhaAtual("");
      setSenhaNova("");
    } catch (err) {
      setErro(err instanceof Error ? err.message : "Erro ao atualizar");
    }
  }

  if (!user) return null;

  return (
    <AppShell title="Configurações" subtitle="Perfil e segurança da conta" badge="Conta" onLogout={() => router.push("/login")}>
      <section className="card" style={{ padding: "1.25rem", maxWidth: 480 }}>
        <p className="mutedText">Papel: {traduzirPapel(user.papel)}</p>
        {msg ? <p className="metaChip" style={{ color: "var(--positive)" }}>{msg}</p> : null}
        {erro ? <p className="errorText">{erro}</p> : null}
        <form onSubmit={onSubmit} className="form">
          <label className="field"><span>Nome</span><input value={nome} onChange={(e) => setNome(e.target.value)} required /></label>
          <label className="field"><span>E-mail</span><input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
          <label className="field"><span>Senha atual</span><input type="password" value={senhaAtual} onChange={(e) => setSenhaAtual(e.target.value)} /></label>
          <label className="field"><span>Nova senha</span><input type="password" value={senhaNova} onChange={(e) => setSenhaNova(e.target.value)} minLength={8} /></label>
          <button className="btnPrimary" type="submit">Salvar alterações</button>
        </form>
      </section>

      {user.papel === "admin" ? (
        <section className="card" style={{ padding: "1.25rem", maxWidth: 480, marginTop: "1rem" }}>
          <h2 style={{ fontSize: "1rem", marginBottom: "0.5rem" }}>Motor de busca</h2>
          <p className="mutedText">Reindexa notícias antigas no Meilisearch.</p>
          {backfillMsg ? <p className="metaChip">{backfillMsg}</p> : null}
          <button className="btnGhost" type="button" onClick={onBackfill} disabled={backfillLoading}>
            {backfillLoading ? "Indexando..." : "Executar reindexação"}
          </button>
        </section>
      ) : null}
    </AppShell>
  );
}
