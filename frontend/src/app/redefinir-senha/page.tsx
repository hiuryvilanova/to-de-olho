"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { redefinirSenha } from "@/lib/api";

export default function RedefinirSenhaPage() {
  const router = useRouter();
  const [token, setToken] = useState("");
  const [senha, setSenha] = useState("");
  const [confirmacao, setConfirmacao] = useState("");
  const [loading, setLoading] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  useEffect(() => {
    setToken(new URLSearchParams(window.location.search).get("token") || "");
  }, []);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (senha !== confirmacao) {
      setErro("As senhas não coincidem");
      return;
    }
    if (!token) {
      setErro("Código inválido. Solicite um novo link.");
      return;
    }
    setLoading(true);
    setErro(null);
    try {
      await redefinirSenha(token, senha);
      router.push("/login");
    } catch (err) {
      setErro(err instanceof Error ? err.message : "Erro ao redefinir senha");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="authLayout">
      <section className="authPanel">
        <div className="card authCard">
          <p className="badge">Nova senha</p>
          <h1>Redefinir senha</h1>
          <form onSubmit={onSubmit} className="form">
            <label className="field">
              <span>Nova senha</span>
              <input type="password" value={senha} onChange={(e) => setSenha(e.target.value)} minLength={8} required />
            </label>
            <label className="field">
              <span>Confirmar senha</span>
              <input type="password" value={confirmacao} onChange={(e) => setConfirmacao(e.target.value)} minLength={8} required />
            </label>
            {erro ? <p className="errorText">{erro}</p> : null}
            <button className="btnPrimary fullWidth" type="submit" disabled={loading}>
              {loading ? "Salvando..." : "Salvar nova senha"}
            </button>
            <Link href="/login" className="btnGhost fullWidth" style={{ textAlign: "center" }}>
              Ir para login
            </Link>
          </form>
        </div>
      </section>
    </main>
  );
}
