"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { AppShell } from "@/components/AppShell";
import { useRequireAuth } from "@/components/AuthProvider";
import { StatusBadge } from "@/components/StatusBadge";
import { traduzirTipoRegra, traduzirCondicaoRegra } from "@/lib/labels";
import { createRegraAlerta, deleteRegraAlerta, listRegrasAlerta, type RegraAlerta } from "@/lib/api";
import { canWrite } from "@/lib/auth";

export default function RegrasAlertaPage() {
  const router = useRouter();
  const { user } = useRequireAuth();
  const [regras, setRegras] = useState<RegraAlerta[]>([]);
  const [nome, setNome] = useState("");
  const [tipo, setTipo] = useState("sentimento_negativo");
  const [valor, setValor] = useState(3);

  async function carregar() {
    setRegras(await listRegrasAlerta());
  }

  useEffect(() => {
    if (user) carregar();
  }, [user]);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    await createRegraAlerta(undefined, {
      nome,
      tipo,
      condicao: "gte",
      valor,
      ativa: true,
      pessoa_id: null,
      descricao: null,
    });
    setNome("");
    await carregar();
  }

  if (!user) return null;

  return (
    <AppShell
      title="Regras de alerta"
      subtitle="Configure condições personalizadas"
      badge="Alertas"
      onLogout={() => router.push("/login")}
    >
      {canWrite(user) ? (
        <section className="card" style={{ padding: "1.25rem" }}>
          <h2>Nova regra</h2>
          <form onSubmit={onCreate} className="form">
            <label className="field">
              <span>Nome</span>
              <input value={nome} onChange={(e) => setNome(e.target.value)} required />
            </label>
            <label className="field">
              <span>Tipo</span>
              <select value={tipo} onChange={(e) => setTipo(e.target.value)} style={{ padding: "0.72rem", borderRadius: 10, background: "rgba(7,11,20,0.8)", color: "inherit", border: "1px solid var(--border-strong)" }}>
                <option value="sentimento_negativo">Sentimento negativo</option>
                <option value="risco_alto">Risco alto</option>
                <option value="spike">Pico de negativas (7 dias)</option>
              </select>
            </label>
            <label className="field">
              <span>Valor mínimo (pico)</span>
              <input type="number" value={valor} onChange={(e) => setValor(Number(e.target.value))} min={1} />
            </label>
            <button className="btnPrimary" type="submit">Criar regra</button>
          </form>
        </section>
      ) : null}
      <ul className="dataList">
        {regras.map((r) => (
          <li key={r.id} className="dataItem">
            <div>
              <span className="dataItemTitle">{r.nome}</span>
              <p className="dataItemMeta">{traduzirTipoRegra(r.tipo)} · {traduzirCondicaoRegra(r.condicao)} {r.valor}</p>
            </div>
            <div className="actionsInline">
              <StatusBadge value={r.ativa ? "ativa" : "inativa"} />
              {canWrite(user) ? (
                <button
                  className="btnGhost"
                  type="button"
                  onClick={async () => {
                    await deleteRegraAlerta(undefined, r.id);
                    await carregar();
                  }}
                >
                  Excluir
                </button>
              ) : null}
            </div>
          </li>
        ))}
      </ul>
    </AppShell>
  );
}
