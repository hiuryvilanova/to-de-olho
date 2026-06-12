"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";

import { esqueciSenha } from "@/lib/api";

export default function EsqueciSenhaPage() {
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [devToken, setDevToken] = useState<string | null>(null);
  const [erro, setErro] = useState<string | null>(null);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setErro(null);
    setMsg(null);
    setDevToken(null);
    try {
      const res = await esqueciSenha(email);
      setMsg(res.message);
      if (res.dev_token) setDevToken(res.dev_token);
    } catch (err) {
      setErro(err instanceof Error ? err.message : "Erro ao solicitar recuperação");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="authLayout">
      <section className="authPanel">
        <div className="card authCard">
          <p className="badge">Recuperação</p>
          <h1>Esqueci minha senha</h1>
          <p className="mutedText">Informe seu email para receber o link de redefinição.</p>
          <form onSubmit={onSubmit} className="form">
            <label className="field">
              <span>E-mail</span>
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
            </label>
            {msg ? <p className="metaChip">{msg}</p> : null}
            {devToken ? (
              <p className="mutedText">
                [DEV] Código de redefinição:{" "}
                <Link href={`/redefinir-senha?token=${encodeURIComponent(devToken)}`}>
                  redefinir senha
                </Link>
              </p>
            ) : null}
            {erro ? <p className="errorText">{erro}</p> : null}
            <button className="btnPrimary fullWidth" type="submit" disabled={loading}>
              {loading ? "Enviando..." : "Enviar link"}
            </button>
            <Link href="/login" className="btnGhost fullWidth" style={{ textAlign: "center" }}>
              Voltar ao login
            </Link>
          </form>
        </div>
      </section>
    </main>
  );
}
