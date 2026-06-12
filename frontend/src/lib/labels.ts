/** Rótulos e traduções de valores da API para português. */

const PAPEL: Record<string, string> = {
  admin: "Administrador",
  analista: "Analista",
  leitor: "Leitor",
};

const STATUS_COLETA: Record<string, string> = {
  pendente: "Pendente",
  executando: "Executando",
  concluida: "Concluída",
  falha: "Falha",
  parado: "Parado",
  enfileirando: "Enfileirando…",
  "enfileirando...": "Enfileirando…",
  "executando...": "Executando…",
};

const TIPO_ALERTA: Record<string, string> = {
  noticia_negativa: "Notícia negativa",
  risco_reputacional: "Risco reputacional",
  crise_spike: "Crise (pico)",
  spike: "Pico de negativas",
};

const SEVERIDADE: Record<string, string> = {
  critico: "Crítico",
  alto: "Alto",
  medio: "Médio",
  baixo: "Baixo",
  info: "Informativo",
};

const RISCO: Record<string, string> = {
  alto: "Alto",
  medio: "Médio",
  baixo: "Baixo",
};

const SENTIMENTO: Record<string, string> = {
  positivo: "Positivo",
  negativo: "Negativo",
  neutro: "Neutro",
  misto: "Misto",
};

const TIPO_REGRA: Record<string, string> = {
  sentimento_negativo: "Sentimento negativo",
  risco_alto: "Risco alto",
  spike: "Pico de negativas",
};

const CONDICAO_REGRA: Record<string, string> = {
  gte: "Maior ou igual a",
  eq: "Igual a",
  gt: "Maior que",
  lt: "Menor que",
};

const TIPO_FONTE: Record<string, string> = {
  media: "Mídia",
  oficial: "Oficial",
  jornalistica: "Jornalística",
  blog: "Blog",
  social: "Rede social",
};

const GRAFO_TIPO: Record<string, string> = {
  pessoa: "Pessoa",
  noticia: "Notícia",
  fonte: "Fonte",
  tema: "Tema",
};

const LEITURA: Record<string, string> = {
  lido: "Lido",
  novo: "Novo",
  ativa: "Ativa",
  inativa: "Inativa",
};

function traduzir(mapa: Record<string, string>, valor: string | null | undefined): string {
  if (!valor) return "";
  const chave = valor.trim().toLowerCase();
  return mapa[chave] ?? valor;
}

export function traduzirPapel(papel: string | null | undefined): string {
  return traduzir(PAPEL, papel);
}

export function traduzirStatusColeta(status: string | null | undefined): string {
  return traduzir(STATUS_COLETA, status);
}

export function traduzirTipoAlerta(tipo: string | null | undefined): string {
  return traduzir(TIPO_ALERTA, tipo);
}

export function traduzirSeveridade(severidade: string | null | undefined): string {
  return traduzir(SEVERIDADE, severidade);
}

export function traduzirRisco(risco: string | null | undefined): string {
  return traduzir(RISCO, risco);
}

export function traduzirSentimento(sentimento: string | null | undefined): string {
  return traduzir(SENTIMENTO, sentimento);
}

export function traduzirTipoRegra(tipo: string | null | undefined): string {
  return traduzir(TIPO_REGRA, tipo);
}

export function traduzirCondicaoRegra(condicao: string | null | undefined): string {
  return traduzir(CONDICAO_REGRA, condicao);
}

export function traduzirTipoFonte(tipo: string | null | undefined): string {
  return traduzir(TIPO_FONTE, tipo);
}

export function traduzirGrafoTipo(tipo: string | null | undefined): string {
  return traduzir(GRAFO_TIPO, tipo);
}

export function traduzirLeitura(valor: string | null | undefined): string {
  return traduzir(LEITURA, valor);
}

/** Traduz valor genérico conhecido ou devolve o original. */
export function traduzirValor(valor: string | null | undefined): string {
  if (!valor) return "";
  const chave = valor.trim().toLowerCase();
  return (
    PAPEL[chave] ??
    STATUS_COLETA[chave] ??
    TIPO_ALERTA[chave] ??
    SEVERIDADE[chave] ??
    RISCO[chave] ??
    SENTIMENTO[chave] ??
    TIPO_REGRA[chave] ??
    CONDICAO_REGRA[chave] ??
    TIPO_FONTE[chave] ??
    GRAFO_TIPO[chave] ??
    LEITURA[chave] ??
    valor
  );
}

/** Formata data ISO (YYYY-MM-DD) para PT-BR (DD/MM/YYYY) sem desvios de fuso horário. */
export function formatLocalDate(dateStr: string | null | undefined): string {
  if (!dateStr) return "Data desconhecida";
  // Extrai apenas a parte YYYY-MM-DD
  const clean = dateStr.split("T")[0];
  const parts = clean.split("-");
  if (parts.length !== 3) return dateStr;
  const [year, month, day] = parts;
  return `${day}/${month}/${year}`;
}
