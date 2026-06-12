import Link from "next/link";

import { IconArrowRight, IconEye } from "@/components/Icons";
import { getPublicStats } from "@/lib/api";

export default async function HomePage() {
  let stats = { pessoas_monitoradas: 0, noticias_coletadas: 0, mencoes_identificadas: 0 };
  try {
    stats = await getPublicStats();
  } catch {
    // API offline — landing still works
  }

  return (
    <main className="home">
      <div className="homeGlow homeGlow--left" aria-hidden />
      <div className="homeGlow homeGlow--right" aria-hidden />

      <nav className="landingNav">
        <div className="landingBrand">
          <span className="brandMark"><IconEye /></span>
          <strong>Tô de Olho</strong>
        </div>
        <div className="landingNavActions">
          <Link href="/login" className="btnGhost">Entrar</Link>
          <Link href="/dashboard" className="btnPrimary">Painel</Link>
        </div>
      </nav>

      <section className="landingHero">
        <p className="badge">Plataforma de inteligência reputacional</p>
        <h1>
          Monitore reputação pública com{" "}
          <span className="textGradient">precisão de mercado</span>
        </h1>
        <p className="heroLead">
          Coleta automática, análise de sentimento com IA, detecção de crises,
          ranking de fontes e inteligência avançada — tudo em um painel unificado.
        </p>

        <div className="landingStats">
          <div className="landingStat">
            <strong>{stats.pessoas_monitoradas}</strong>
            <span>Pessoas monitoradas</span>
          </div>
          <div className="landingStat">
            <strong>{stats.noticias_coletadas}</strong>
            <span>Notícias indexadas</span>
          </div>
          <div className="landingStat">
            <strong>{stats.mencoes_identificadas}</strong>
            <span>Menções analisadas</span>
          </div>
        </div>

        <div className="heroActions">
          <Link className="btnPrimary btnLarge" href="/login">
            Começar agora <IconArrowRight />
          </Link>
          <Link className="btnGhost btnLarge" href="/dashboard">
            Ver demonstração
          </Link>
        </div>
      </section>

      <section className="landingFeatures">
        <article className="featureCard">
          <div className="featureIcon">📡</div>
          <h3>Coleta 24/7</h3>
          <p>NewsAPI, GNews e RSS com filas Celery e nova tentativa automática.</p>
        </article>
        <article className="featureCard">
          <div className="featureIcon">🧠</div>
          <h3>IA de sentimento</h3>
          <p>BERTimbau classifica menções, temas e riscos em tempo real.</p>
        </article>
        <article className="featureCard">
          <div className="featureIcon">🚨</div>
          <h3>Alertas de crise</h3>
          <p>Detecção de picos negativos com notificação via webhook e Telegram.</p>
        </article>
        <article className="featureCard">
          <div className="featureIcon">📊</div>
          <h3>Inteligência V3</h3>
          <p>Grafo de conexões, comparativos e mapa de narrativas dominantes.</p>
        </article>
      </section>

      <footer className="landingFooter">
        <span>Tô de Olho · Monitoramento reputacional</span>
        <Link href="/login">Acessar plataforma</Link>
      </footer>
    </main>
  );
}
