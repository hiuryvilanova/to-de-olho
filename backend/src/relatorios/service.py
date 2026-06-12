"""Geração de relatórios PDF."""

from jinja2 import Template

from src.pessoas.schemas import PessoaResumo

REPORT_TEMPLATE = Template("""
<!DOCTYPE html>
<html lang="pt-BR">
<head><meta charset="utf-8"><title>Relatório — {{ nome }}</title>
<style>
  body { font-family: sans-serif; margin: 40px; color: #1a1a1a; }
  h1 { color: #4f46e5; }
  .score { font-size: 48px; font-weight: bold; color: #4f46e5; }
  table { width: 100%; border-collapse: collapse; margin-top: 20px; }
  th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
  th { background: #f3f4f6; }
</style>
</head>
<body>
  <h1>Relatório Reputacional</h1>
  <h2>{{ nome }}</h2>
  <p>{{ cargo }} · {{ cidade }}</p>
  <p class="score">IERP: {{ score }}</p>
  <table>
    <tr><th>Métrica</th><th>Valor</th></tr>
    <tr><td>Total de menções</td><td>{{ total_mencoes }}</td></tr>
    <tr><td>Positivas</td><td>{{ positivas }}</td></tr>
    <tr><td>Negativas</td><td>{{ negativas }}</td></tr>
    <tr><td>Neutras</td><td>{{ neutras }}</td></tr>
    <tr><td>Risco geral</td><td>{{ risco }}</td></tr>
    <tr><td>Tema dominante</td><td>{{ tema }}</td></tr>
    <tr><td>Fonte principal</td><td>{{ fonte }}</td></tr>
  </table>
  <p style="margin-top:40px;color:#666;font-size:12px;">Gerado por Tô de Olho</p>
</body>
</html>
""")


def render_relatorio_html(resumo: PessoaResumo) -> str:
    p = resumo.pessoa
    return REPORT_TEMPLATE.render(
        nome=p.nome,
        cargo=p.cargo or "—",
        cidade=p.cidade or "—",
        score=resumo.score_reputacional,
        total_mencoes=resumo.total_mencoes,
        positivas=resumo.mencoes_positivas,
        negativas=resumo.mencoes_negativas,
        neutras=resumo.mencoes_neutras,
        risco=resumo.risco_geral,
        tema=resumo.tema_dominante or "—",
        fonte=resumo.fonte_mais_frequente or "—",
    )


def render_relatorio_pdf(resumo: PessoaResumo) -> bytes:
    html = render_relatorio_html(resumo)
    try:
        from weasyprint import HTML

        return HTML(string=html).write_pdf()
    except Exception:
        return html.encode("utf-8")
