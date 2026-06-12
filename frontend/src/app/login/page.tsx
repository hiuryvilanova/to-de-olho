"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

import { login, register } from "@/lib/api";
import { setAuth } from "@/lib/auth";

export default function LoginPage() {
  const router = useRouter();
  const [nome, setNome] = useState("");
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [modoCadastro, setModoCadastro] = useState(false);
  const [loading, setLoading] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setErro(null);
    try {
      const result = modoCadastro
        ? await register(nome, email, senha)
        : await login(email, senha);
      setAuth(null, result.usuario);
      router.push("/dashboard");
    } catch (err) {
      setErro(err instanceof Error ? err.message : "Falha na autenticação");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="authLayout">
      <aside className="authShowcase">
        <p className="badge">Plataforma</p>
        <h2>Monitore reputação com clareza e precisão</h2>
        <p>
          Centralize menções, acompanhe sentimentos e receba alertas antes que
          uma crise se amplie.
        </p>
        <div className="authStats">
          <div className="authStat">
            <strong>24/7</strong>
            <span>Coleta automática</span>
          </div>
          <div className="authStat">
            <strong>IA</strong>
            <span>Análise de sentimento</span>
          </div>
          <div className="authStat">
            <strong>V3</strong>
            <span>Inteligência avançada</span>
          </div>
        </div>
      </aside>

      <section className="authPanel">
        <div className="card authCard">
          <p className="badge">{modoCadastro ? "Cadastro" : "Acesso"}</p>
          <h1>{modoCadastro ? "Criar conta" : "Entrar"}</h1>
          <p className="mutedText">
            {modoCadastro
              ? "Preencha os dados para começar a monitorar."
              : "Use seu email e senha para acessar o painel."}
          </p>

          <form onSubmit={onSubmit} className="form">
            {modoCadastro ? (
              <label className="field">
                <span>Nome</span>
                <input
                  type="text"
                  value={nome}
                  onChange={(e) => setNome(e.target.value)}
                  required
                  minLength={2}
                  placeholder="Seu nome completo"
                />
              </label>
            ) : null}

            <label className="field">
              <span>E-mail</span>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                placeholder="voce@exemplo.com"
              />
            </label>

            <label className="field">
              <span>Senha</span>
              <input
                type="password"
                value={senha}
                onChange={(e) => setSenha(e.target.value)}
                required
                minLength={8}
                placeholder="Mínimo 8 caracteres"
              />
            </label>

            {!modoCadastro ? (
              <Link href="/esqueci-senha" className="mutedText" style={{ fontSize: "0.875rem" }}>
                Esqueci minha senha
              </Link>
            ) : null}

            {erro ? <p className="errorText">{erro}</p> : null}

            <button className="btnPrimary fullWidth" type="submit" disabled={loading}>
              {loading
                ? "Processando..."
                : modoCadastro
                  ? "Criar conta e entrar"
                  : "Entrar no painel"}
            </button>

            <button
              className="btnGhost fullWidth"
              type="button"
              onClick={() => {
                setErro(null);
                setModoCadastro((v) => !v);
              }}
            >
              {modoCadastro ? "Já tenho conta" : "Criar nova conta"}
            </button>
          </form>
        </div>
      </section>
    </main>
  );
}
